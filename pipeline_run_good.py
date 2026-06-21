import os
import uuid
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv
from faker import Faker
from google.cloud import bigquery

load_dotenv()

fake = Faker()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BQ_DATASET")
TABLE = os.getenv("BQ_TABLE")

CATEGORIES = ["Electronics", "Clothing", "Books", "Home", "Sports"]
STATUSES = ["pending", "confirmed", "shipped", "delivered", "cancelled"]

def generate_clean_orders(n=1000):
    # generate n clean synthetic orders with no anomalies
    orders = []
    for _ in range(n):
        order_date = fake.date_between(start_date="-90d", end_date="today")
        orders.append({
            "order_id": str(uuid.uuid4()),
            "customer_id": f"CUST-{random.randint(1000, 9999)}",
            "customer_email": fake.email(),
            "product_name": fake.word().capitalize() + " " + random.choice(["Pro", "Lite", "Plus", "Basic"]),
            "category": random.choice(CATEGORIES),
            "order_amount": round(random.uniform(100, 5000), 2),
            "order_status": random.choice(STATUSES),
            "order_date": order_date.isoformat(),
            "created_at": datetime.utcnow().isoformat(),
        })
    return orders

def load_to_bigquery(rows):
    # load rows to BQ, overwrite table on each run to simulate a fresh pipeline load
    client = bigquery.Client(project=PROJECT_ID)
    table_ref = f"{PROJECT_ID}.{DATASET}.{TABLE}"

    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        schema=[
            bigquery.SchemaField("order_id", "STRING"),
            bigquery.SchemaField("customer_id", "STRING"),
            bigquery.SchemaField("customer_email", "STRING"),
            bigquery.SchemaField("product_name", "STRING"),
            bigquery.SchemaField("category", "STRING"),
            bigquery.SchemaField("order_amount", "FLOAT64"),
            bigquery.SchemaField("order_status", "STRING"),
            bigquery.SchemaField("order_date", "DATE"),
            bigquery.SchemaField("created_at", "TIMESTAMP"),
        ],
    )

    job = client.load_table_from_json(rows, table_ref, job_config=job_config)
    job.result()

    print(f"Loaded {len(rows)} clean rows.")

if __name__ == "__main__":
    orders = generate_clean_orders(1000)
    load_to_bigquery(orders)