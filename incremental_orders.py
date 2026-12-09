"""
Loads only NEW or CHANGED orders from source_db into warehouse_db.staging.orders_inc.

Key ideas:
  WATERMARK  highest updated_at already loaded (read from staging.etl_run_log)
  LOOKBACK   re-read the last few days before the watermark, to catch late changes
  UPSERT     insert new orders, update existing ones, so no duplicates
  RUN LOG    every run is recorded: when, status, rows, watermark before and after

Usage:  python incremental_orders.py 2017-06-30
The date is a pretend "today": only rows updated up to the end of that day are loaded.
(Olist is a static dataset, so this is how we simulate data arriving over time.)
"""
import os
import sys

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

TABLE = "orders"
LOOKBACK_DAYS = 3
EPOCH = pd.Timestamp("1970-01-01")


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


src = pg_engine("source_db")
wh = pg_engine("warehouse_db")

COLUMNS = [
    "order_id", "customer_id", "order_status", "order_purchase_timestamp",
    "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date", "updated_at",
]
TS_COLS = [c for c in COLUMNS if c not in ("order_id", "customer_id", "order_status")]

# EXTRACT: only rows changed inside the time window (the dates in the source are stored as text)
EXTRACT_SQL = text("""
    SELECT order_id, customer_id, order_status,
           CAST(order_purchase_timestamp      AS timestamp) AS order_purchase_timestamp,
           CAST(order_approved_at             AS timestamp) AS order_approved_at,
           CAST(order_delivered_carrier_date  AS timestamp) AS order_delivered_carrier_date,
           CAST(order_delivered_customer_date AS timestamp) AS order_delivered_customer_date,
           CAST(order_estimated_delivery_date AS timestamp) AS order_estimated_delivery_date,
           updated_at
    FROM public.orders
    WHERE updated_at > :lower AND updated_at < :upper
""")

# UPSERT: insert new orders; if the order_id already exists, update it instead
col_list = ", ".join(COLUMNS)
set_list = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c != "order_id")
UPSERT_SQL = text(f"""
    INSERT INTO staging.orders_inc ({col_list}, _loaded_at)
    SELECT {col_list}, now() FROM staging.orders_delta
    ON CONFLICT (order_id) DO UPDATE SET {set_list}, _loaded_at = now()
""")


def main(as_of):
    upper = pd.Timestamp(as_of) + pd.Timedelta(days=1)  # load up to the END of that day

    # 1. Read the watermark from the last SUCCESSFUL run, and open a run-log entry.
    #    A failed run never moves the watermark, so the next run retries the same rows.
    with wh.begin() as c:
        since = c.execute(text(
            "SELECT max(watermark_after) FROM staging.etl_run_log "
            "WHERE table_name = :t AND status = 'success'"), {"t": TABLE}).scalar()
        run_id = c.execute(text(
            "INSERT INTO staging.etl_run_log (table_name, started_at, status, watermark_before) "
            "VALUES (:t, now(), 'running', :wb) RETURNING run_id"),
            {"t": TABLE, "wb": since}).scalar()

    try:
        # 2. EXTRACT rows changed after (watermark - lookback). First run: take everything.
        lower = pd.Timestamp(since) - pd.Timedelta(days=LOOKBACK_DAYS) if since else EPOCH
        with src.connect() as c:
            df = pd.read_sql(EXTRACT_SQL, c, params={"lower": lower, "upper": upper})
        n = len(df)

        n_new = n_updated = 0
        new_wm = pd.Timestamp(since) if since else None
        if n > 0:
            for col in TS_COLS:  # make sure these are real timestamps even if a column is all empty
                df[col] = pd.to_datetime(df[col])

            # 3. LOAD the changed rows into a small delta table (replaced on every run)
            df.to_sql("orders_delta", wh, schema="staging", if_exists="replace", index=False)

            with wh.begin() as c:
                # how many of these orders do we already have? those are updates, not new
                n_updated = c.execute(text(
                    "SELECT count(*) FROM staging.orders_delta d "
                    "JOIN staging.orders_inc t USING (order_id)")).scalar()
                n_new = n - n_updated
                # 4. UPSERT the delta into the staging table
                c.execute(UPSERT_SQL)

            batch_max = df["updated_at"].max()
            new_wm = batch_max if new_wm is None else max(batch_max, new_wm)

        # 5. Close the run-log entry with the new watermark
        with wh.begin() as c:
            c.execute(text(
                "UPDATE staging.etl_run_log SET finished_at = now(), status = 'success', "
                "rows_extracted = :n, watermark_after = :wa WHERE run_id = :id"),
                {"n": n, "wa": new_wm, "id": run_id})

        print(f"run {run_id}: extracted {n:,} rows ({n_new:,} new, {n_updated:,} updated)")
        print(f"watermark: {since} -> {new_wm}")

    except Exception:
        with wh.begin() as c:
            c.execute(text(
                "UPDATE staging.etl_run_log SET finished_at = now(), status = 'failed' "
                "WHERE run_id = :id"), {"id": run_id})
        raise


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python incremental_orders.py YYYY-MM-DD")
    main(sys.argv[1])
