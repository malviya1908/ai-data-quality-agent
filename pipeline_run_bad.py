import os
import uuid
import random
from datetime import datetime
from dotenv import load_dotenv
from faker import Faker
from google.cloud import bigquery

load_dotenv()

fake = Faker()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BQ_DATASET")
TABLE = os.getenv("BQ_TABLE")

CATEGORIES = ["Electronics", "Clothing", "Books", "Home", "Sports", "Furniture"]  # Furniture is new/unknown
STATUSES = ["pending", "confirmed", "shipped", "delivered", "cancelled", "refunded"]  # refunded is new/unknown

def generate_anomalous_orders(n=200):
    # generate only 200 rows to simulate a partial pipeline failure
    orders = []
    duplicate_ids = [str(uuid.uuid4()) for _ in range(50)]  # 50 ids that will be reused to create duplicates

    for i in range(n):
        order_date = fake.date_between(start_date="-90d", end_date="today")

        # reuse a duplicate id for first 50 rows to simulate dedup bug
        order_id = duplicate_ids[i] if i < 50 else str(uuid.uuid4())

        # force 40% of emails to be null to simulate CRM sync issue
        customer_email = None if random.random() < 0.4 else fake.email()

        # inject bad order amounts for ~10% of rows
        if random.random() < 0.1:
            order_amount = random.choice([-999.0, 0.0])
        else:
            order_amount = round(random.uniform(100, 5000), 2)

        orders.append({
            "order_id": order_id,
            "customer_id": f"CUST-{random.randint(1000, 9999)}",
            "customer_email": customer_email,
            "product_name": fake.word().capitalize() + " " + random.choice(["Pro", "Lite", "Plus", "Basic"]),
            "category": random.choice(CATEGORIES),
            "order_amount": order_amount,
            "order_status": random.choice(STATUSES),
            "order_date": order_date.isoformat(),
            "created_at": datetime.utcnow().isoformat(),
        })

    # duplicate the first 50 rows again to guarantee duplicates appear in the table
    orders += [
        {**orders[i], "created_at": datetime.utcnow().isoformat()}
        for i in range(50)
    ]

    return orders

def load_to_bigquery(rows):
    # overwrite the table so agent always checks the latest pipeline run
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

    print(f"Loaded {len(rows)} anomalous rows.")

if __name__ == "__main__":
    orders = generate_anomalous_orders(200)
    load_to_bigquery(orders)