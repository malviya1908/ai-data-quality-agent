import os
import yaml
from dotenv import load_dotenv
from google.cloud import bigquery
from langchain.tools import tool

load_dotenv()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BQ_DATASET")
TABLE = os.getenv("BQ_TABLE")

# full table reference used in every query
TABLE_REF = f"`{PROJECT_ID}.{DATASET}.{TABLE}`"

client = bigquery.Client(project=PROJECT_ID)

def load_config():
    # load baseline expectations from config yaml
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "agent_config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

config = load_config()
baseline = config["baseline"]


@tool
def get_row_count(input: str = "") -> str:
    """Returns total row count in the orders table and flags if it dropped below expected."""
    query = f"SELECT COUNT(*) as row_count FROM {TABLE_REF}"
    result = client.query(query).result()
    count = list(result)[0]["row_count"]
    expected = baseline["expected_row_count"]
    status = "OK" if count >= expected * 0.9 else "ANOMALY"
    return f"Row count: {count} | Expected: ~{expected} | Status: {status}"


@tool
def get_null_stats(input: str = "") -> str:
    """Returns null percentage for customer_email and order_amount columns."""
    query = f"""
        SELECT
            COUNTIF(customer_email IS NULL) / COUNT(*) * 100 AS customer_email_null_pct,
            COUNTIF(order_amount IS NULL) / COUNT(*) * 100 AS order_amount_null_pct
        FROM {TABLE_REF}
    """
    result = list(client.query(query).result())[0]
    email_null = round(result["customer_email_null_pct"], 2)
    amount_null = round(result["order_amount_null_pct"], 2)

    max_nulls = baseline["max_null_pct"]
    email_status = "OK" if email_null <= max_nulls["customer_email"] else "ANOMALY"
    amount_status = "OK" if amount_null <= max_nulls["order_amount"] else "ANOMALY"

    return (
        f"customer_email null%: {email_null}% | Status: {email_status}\n"
        f"order_amount null%: {amount_null}% | Status: {amount_status}"
    )


@tool
def get_duplicate_count(input: str = "") -> str:
    """Returns the count of duplicate order_ids in the orders table."""
    query = f"""
        SELECT COUNT(*) as duplicate_count FROM (
            SELECT order_id, COUNT(*) as cnt
            FROM {TABLE_REF}
            GROUP BY order_id
            HAVING cnt > 1
        )
    """
    result = list(client.query(query).result())[0]
    dupes = result["duplicate_count"]
    max_dupes = baseline["max_duplicate_count"]
    status = "OK" if dupes <= max_dupes else "ANOMALY"
    return f"Duplicate order_ids: {dupes} | Status: {status}"


@tool
def get_column_stats(input: str = "") -> str:
    """Returns min, max, avg, stddev for order_amount to detect price anomalies."""
    query = f"""
        SELECT
            MIN(order_amount) as min_amount,
            MAX(order_amount) as max_amount,
            ROUND(AVG(order_amount), 2) as avg_amount,
            ROUND(STDDEV(order_amount), 2) as stddev_amount
        FROM {TABLE_REF}
    """
    result = list(client.query(query).result())[0]
    min_a = result["min_amount"]
    max_a = result["max_amount"]
    avg_a = result["avg_amount"]
    std_a = result["stddev_amount"]

    expected_min = baseline["order_amount"]["min"]
    expected_max = baseline["order_amount"]["max"]
    status = "OK" if min_a >= expected_min and max_a <= expected_max else "ANOMALY"

    return (
        f"order_amount - min: {min_a}, max: {max_a}, avg: {avg_a}, stddev: {std_a} | Status: {status}"
    )


@tool
def get_value_distribution(input: str = "") -> str:
    """Checks for unknown category or order_status values not present in the baseline."""
    cat_query = f"SELECT DISTINCT category FROM {TABLE_REF}"
    status_query = f"SELECT DISTINCT order_status FROM {TABLE_REF}"

    found_categories = {row["category"] for row in client.query(cat_query).result()}
    found_statuses = {row["order_status"] for row in client.query(status_query).result()}

    valid_cats = set(baseline["valid_categories"])
    valid_statuses = set(baseline["valid_statuses"])

    new_cats = found_categories - valid_cats
    new_statuses = found_statuses - valid_statuses

    cat_status = "OK" if not new_cats else f"ANOMALY - unknown values: {new_cats}"
    status_status = "OK" if not new_statuses else f"ANOMALY - unknown values: {new_statuses}"

    return (
        f"category: {cat_status}\n"
        f"order_status: {status_status}"
    )