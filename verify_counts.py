"""Compares row counts for every table across source_db, local staging and BigQuery staging."""
import os

from google.cloud import bigquery
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT = "olist-warehouse-517209"
TABLES = [
    "customers", "geolocation", "order_items", "order_payments",
    "order_reviews", "orders", "products", "sellers", "category_translation",
]


def pg_engine(db):
    url = URL.create("postgresql+psycopg2", username="postgres",
                     password=os.environ["PG_PASSWORD"], host="localhost",
                     port=5440, database=db)
    return create_engine(url)


src, wh = pg_engine("source_db"), pg_engine("warehouse_db")
bq = bigquery.Client(project=PROJECT)

print(f"{'table':22}{'source':>10}{'local':>10}{'bigquery':>10}  match")
for t in TABLES:
    with src.connect() as c:
        n_src = c.execute(text(f"SELECT count(*) FROM public.{t}")).scalar()
    with wh.connect() as c:
        n_loc = c.execute(text(f"SELECT count(*) FROM staging.{t}")).scalar()
    n_bq = list(bq.query(f"SELECT count(*) FROM `{PROJECT}.staging.{t}`").result())[0][0]
    ok = "OK" if n_src == n_loc == n_bq else "MISMATCH"
    print(f"{t:22}{n_src:>10,}{n_loc:>10,}{n_bq:>10,}  {ok}")
