import os
import pandas as pd
from google.cloud import bigquery
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


PROJECT = "olist-warehouse-517209"  # BigQuery project ID

# Tables to copy from source_db.public into staging
TABLES = [
    "customers", "geolocation", "order_items", "order_payments",
    "order_reviews", "orders", "products", "sellers", "category_translation",
]

# --- Conns -----
def pg_engine(db):
   
    url = URL.create(
        "postgresql+psycopg2",
        username="postgres",
        password=os.environ["PG_PASSWORD"],
        host="localhost",
        port=5440,
        database=db,
    )
    return create_engine(url)


src = pg_engine("source_db")     # SOURCE: transactional (OLTP-style) db
wh = pg_engine("warehouse_db")   # TARGET 1: local warehouse
bq = bigquery.Client(project=PROJECT)  # TARGET 2: BigQuery 


# Extract and load
for t in TABLES:
    df = pd.read_sql(f"SELECT * FROM public.{t}", src)

    df["_loaded_at"] = pd.Timestamp.now(tz="UTC")

    # LOAD 1: local staging schema. drops and recreate  table
    
    df.to_sql(t, wh, schema="staging", if_exists="replace",
              index=False, chunksize=10000)
    
    job = bq.load_table_from_dataframe(
        df, f"{PROJECT}.staging.{t}",
        job_config=bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE"),
    )
    job.result()  

    print(f"{t}: {len(df):,} rows -> local staging + BigQuery staging")
