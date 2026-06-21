import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_react_agent
from langchain.agents import AgentExecutor
from langchain.prompts import PromptTemplate
from langchain import hub
from tools.bq_tools import (
    get_row_count,
    get_null_stats,
    get_duplicate_count,
    get_column_stats,
    get_value_distribution,
)
from utils.email_sender import send_quality_report

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# initialize gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=GOOGLE_API_KEY,
    temperature=0.3,
)

tools = [
    get_row_count,
    get_null_stats,
    get_duplicate_count,
    get_column_stats,
    get_value_distribution,
]

# pull standard ReAct prompt template from langchain hub
react_prompt = hub.pull("hwchase17/react")

# build ReAct agent - it decides which tools to call and in what order
agent = create_react_agent(llm=llm, tools=tools, prompt=react_prompt)

agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    handle_parsing_errors=True,
    max_iterations=15,
)

# business context + output format instructions passed to the agent
AGENT_TASK = """
You are a data quality analyst agent for an e-commerce company.

Your job is to inspect the BigQuery table `ecommerce_raw.orders` after each pipeline run and produce a structured quality report.

BUSINESS CONTEXT:
- order_id: unique identifier for each order - duplicates indicate a deduplication bug
- customer_email: used for CRM and marketing - high nulls indicate a CRM sync failure
- order_amount: purchase value in INR - valid range is ₹100 to ₹5000, negatives or zeros indicate a pricing calculation bug
- category: product category - valid values are Electronics, Clothing, Books, Home, Sports - new values indicate an upstream enum change
- order_status: lifecycle stage - valid values are pending, confirmed, shipped, delivered, cancelled - new values indicate a workflow change

BASELINE EXPECTATIONS:
- Row count: ~1000 rows per pipeline run
- customer_email nulls: less than 5%
- order_amount nulls: 0%
- Duplicate order_ids: 0
- order_amount range: ₹100 to ₹5000
- No unknown categories or statuses

YOUR TASK:
1. Call all available tools to collect statistics on the orders table
2. Compare each result against the baseline expectations above
3. Reason about WHY each anomaly might have occurred based on the business context
4. Write a structured quality report in exactly this format:

---
📊 DATA QUALITY REPORT - ecommerce_raw.orders

SUMMARY:
<one line - how many anomalies found, overall PASS or FAIL>

ROW COUNT:
<finding + status emoji ✅ or ❌>

NULL STATS:
<per column finding + status emoji>

DUPLICATES:
<finding + status emoji>

VALUE RANGES:
<order_amount stats + status emoji>

NEW / UNKNOWN VALUES:
<any new categories or statuses found + ⚠️ if present>

AI ANALYSIS:
<2-3 sentences reasoning about what likely went wrong in the pipeline and why, written in plain English>

RECOMMENDATION:
<one clear action the data engineering team should take>
---

Start by calling all tools, then write the report.
"""


def run_agent():
    print("Running data quality agent...")

    result = agent_executor.invoke({"input": AGENT_TASK})

    report = result["output"]

    # determine overall pass/fail for email subject line
    status = "FAIL" if "ANOMALY" in report or "❌" in report else "PASS"

    print("\n========== QUALITY REPORT ==========")
    print(report)
    print("=====================================\n")

    send_quality_report(report, status=status)


if __name__ == "__main__":
    run_agent()