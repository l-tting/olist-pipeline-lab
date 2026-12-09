
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

# postgres conn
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


# Folder holding the unzipped Kaggle CSVs
DATA = Path.home() / "warehouse-project" / "data" / "olist"
engine = pg_engine("source_db")

# Table name in source_db -> CSV file it comes from
tables = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

for table, filename in tables.items():
    df = pd.read_csv(DATA / filename)
    df.to_sql(table, engine, if_exists="replace", index=False, chunksize=10000)
    print(f"{table}: {len(df):,} rows")
