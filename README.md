# AI-Powered Data Quality Agent

An AI agent that automatically inspects BigQuery data after every pipeline run, reasons about anomalies using Google Gemini, and emails a structured quality report.

This is not a simple threshold alert system - Gemini actually reasons about **why** an anomaly likely occurred based on business context.

---

## Architecture

![Architecture](assets/architecture.png)

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI Agent | LangChain ReAct Agent |
| LLM | Google Gemini 2.5 Flash Lite|
| Data Warehouse | Google BigQuery |
| Pipeline | Python (Faker + BQ SDK) |
| Email Alerts | smtplib (Gmail SMTP) |
| Config | python-dotenv + PyYAML |
| GCP Project | Configured via .env |

---

## Project Structure

```
ai-data-quality-agent/
├── pipeline_run_good.py      # loads ~1000 clean synthetic orders to BigQuery
├── pipeline_run_bad.py       # loads ~250 anomalous orders with 6 injected defects
├── quality_agent.py          # main LangChain ReAct agent
├── tools/
│   └── bq_tools.py           # 5 BigQuery stat functions as LangChain @tool
├── utils/
│   └── email_sender.py       # smtplib Gmail email logic
├── config/
│   ├── agent_config.yaml     # baseline expectations + table config
│   └── create_table.sql      # BigQuery DDL for orders table
├── notebooks/
│   └── agent_demo.ipynb      # end-to-end demo notebook
├── assets/
│   └── architecture.png      # architecture diagram
├── .env.example              # environment variable template
└── requirements.txt
```

---

## What the Agent Checks

| Check | Baseline | Anomaly Signal |
|---|---|---|
| Row count | ~1000 rows | Drop below 900 |
| Null emails | < 5% | CRM sync failure |
| Duplicate order IDs | 0 | Deduplication bug |
| Order amount range | ₹100 – ₹5000 | Negative or zero values |
| Unknown categories | None | Upstream enum change |
| Unknown statuses | None | New workflow state |

---

## Injected Anomalies (Bad Pipeline Run)

- Only ~250 rows loaded (row count drop)
- 40% null `customer_email` (CRM sync issue)
- 50 duplicate `order_id` values (dedup bug)
- Negative and zero `order_amount` values (pricing bug)
- New category `Furniture` (upstream enum change)
- New status `refunded` (new workflow state)

---

## Setup

### Prerequisites
- Python 3.10+
- GCP project with BigQuery enabled
- Google Gemini API key from [Google AI Studio](https://aistudio.google.com)
- Gmail account with App Password enabled

### 1. Clone the repo

```bash
git clone https://github.com/your-username/ai-data-quality-agent.git
cd ai-data-quality-agent
```

### 2. Create virtual environment

```bash
python -m venv data-agent-venv
data-agent-venv\Scripts\activate       # Windows
source data-agent-venv/bin/activate    # Mac/Linux
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Fill in your `.env`:

```
GOOGLE_API_KEY=your_gemini_api_key
GCP_PROJECT_ID=your_gcp_project_id
BQ_DATASET=ecommerce_raw
BQ_TABLE=orders
SENDER_EMAIL=your_gmail@gmail.com
SENDER_APP_PASSWORD=your_gmail_app_password
RECIPIENT_EMAIL=your_email@gmail.com
GCP_REGION=asia-south1
```

### 4. Authenticate with GCP

```bash
gcloud auth application-default login
```

### 5. Create BigQuery table

Run `config/create_table.sql` in the BigQuery console.

---

## Running the Agent

### Good pipeline run (clean data → PASS report)

```bash
python pipeline_run_good.py
python quality_agent.py
```

### Bad pipeline run (anomalous data → FAIL report)

```bash
python pipeline_run_bad.py
python quality_agent.py
```

---

## Sample Email Report

### PASS Report (clean data)

```
📊 DATA QUALITY REPORT - ecommerce_raw.orders

SUMMARY: 0 anomalies found - PASS ✅

ROW COUNT: 1000 | Expected: ~1000 ✅
NULL STATS:
  customer_email: 0.0% null ✅
  order_amount: 0.0% null ✅
DUPLICATES: 0 duplicate order_ids ✅
VALUE RANGES: min=102, max=4998, avg=2616 ✅
NEW / UNKNOWN VALUES: None ✅

AI ANALYSIS:
All metrics are within expected baseline. The pipeline ran successfully
with no signs of data quality issues.

RECOMMENDATION:
No action required. Continue monitoring pipeline runs.
```

### FAIL Report (anomalous data)

```
📊 DATA QUALITY REPORT - ecommerce_raw.orders

SUMMARY: 5 anomalies found - FAIL ❌

ROW COUNT: 250 | Expected: ~1000 ❌
NULL STATS:
  customer_email: 40.8% null ❌
  order_amount: 0.0% null ✅
DUPLICATES: 50 duplicate order_ids ❌
VALUE RANGES: min=-999, max=4998, avg=2205 ❌
NEW / UNKNOWN VALUES:
  category: Furniture ⚠️
  order_status: refunded ⚠️

AI ANALYSIS:
The pipeline shows signs of multiple concurrent failures. The significant
row count drop suggests an ingestion issue. High email nulls point to a
CRM sync failure. Duplicate IDs indicate a deduplication bug, and negative
amounts suggest a pricing calculation error.

RECOMMENDATION:
Halt downstream processing. Investigate ingestion pipeline, CRM sync,
deduplication logic, and pricing service before reloading data.
```

---

## Interactive Demo

Open `notebooks/agent_demo.ipynb` to run the full end-to-end flow cell by cell - both pipeline runs, individual tool outputs, and agent reports with full reasoning visible.

---

## Key Design Decisions

- **ReAct agent over hardcoded checks** - the agent decides which tools to call and in what order, making it extensible without code changes
- **Gemini reasons, not just flags** - the LLM provides root cause analysis based on business context, not just threshold breaches
- **Config-driven baselines** - all expectations live in `agent_config.yaml`, not hardcoded in Python
- **Zero hardcoding** - all credentials and config via `.env` and YAML

---

## Author

**Rahul Malviya** - Data Engineer, Mumbai
