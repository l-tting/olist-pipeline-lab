# Lesson 1: Extract and Stage

**Course:** Olist Data Engineering & Data Mining Project  
**Status:** Initial implementation developed; end-to-end verification should be recorded after successful runs.

## 1. Learning Objectives

By the end of this lesson, you should be able to:

- Explain how raw data enters a data platform.
- Distinguish a source database, staging area and data warehouse.
- Understand extraction and loading in a data pipeline.
- Connect Python to PostgreSQL using SQLAlchemy.
- Read CSV and SQL data using Pandas.
- Load data into PostgreSQL and BigQuery.
- Explain full loading and its limitations.

## 2. Project Pipeline

The Olist CSV files are the original data sources. We first ingest them into a PostgreSQL source database. A separate staging process extracts those tables and copies them into staging environments.

```text
Olist CSV Files
       |
       v
Python Ingestion
(load_source.py)
       |
       v
PostgreSQL
(source_db)
       |
       v
Extraction and Staging
(stage.py)
       |
       +------------------+
       |                  |
       v                  v
PostgreSQL             BigQuery
(warehouse_db)         (staging)
       |                  |
       +------------------+
                |
                v
       Data Cleaning
       and Transformation
                |
                v
        Data Warehouse
       (Fact and Dimensions)
                |
                v
        Data Analysis
                |
                v
          Data Mining
                |
                v
       Machine Learning
```

The later warehouse modelling stages will transform prepared data into analytical fact and dimension tables.

## 3. Important Concepts

### 3.1 Dataset and Source Files

A dataset is a collection of related data.

The Olist dataset is supplied as CSV files containing information about customers, orders, order items, payments, reviews, products, sellers, geolocation and category translations.

A CSV file is not itself a database. It is a file containing rows and columns that software can read.

### 3.2 Database, Schema and Table

- **Database:** A container for database objects and data. This project has `source_db` and `warehouse_db`.
- **Schema:** A namespace inside a PostgreSQL database that groups objects such as tables.
- **Table:** Structured data organized into rows and columns.

For example:

`warehouse_db.staging.orders`

This refers to the `orders` table inside the `staging` schema, inside the `warehouse_db` database.

A database and a schema are not the same thing.

### 3.3 Source Database

`source_db` stores the data ingested from the original Olist CSV files.

It acts as the source from which subsequent pipeline stages extract data.

### 3.4 Staging Area

Staging is an intermediate landing area where extracted data is stored before further cleaning, transformation and modelling.

Staging separates source ingestion from downstream analytical processing.

This project has two intended staging destinations:

- PostgreSQL: the `staging` schema inside `warehouse_db`.
- BigQuery: the `staging` dataset inside project `olist-warehouse-517209`.

### 3.5 Data Warehouse

A data warehouse is designed for analytical queries, reporting and decision-making.

Later lessons will introduce dimensional modelling, fact tables, dimensions and OLAP operations.

The staging tables are not yet the final dimensional warehouse.

## 4. ETL and ELT

**ETL** means Extract, Transform, Load.

1. Extract data from a source.
2. Transform the data.
3. Load the transformed result into its destination.

**ELT** means Extract, Load, Transform.

1. Extract data from a source.
2. Load it into the destination.
3. Transform it there.

Our current staging process primarily extracts source tables and loads them into staging. More advanced transformations will be introduced in later lessons.

## 5. Initial Ingestion: `load_source.py`

The initial ingestion script reads each Olist CSV file into a Pandas DataFrame and writes it into PostgreSQL.

The core pattern is:

```python
df = pd.read_csv(DATA / filename)

df.to_sql(
    table,
    engine,
    if_exists="replace",
    index=False,
    chunksize=10000,
)
```

### Understanding the code

- `pd.read_csv()` reads a CSV file into a Pandas DataFrame.
- `df.to_sql()` writes the DataFrame into a database table.
- `if_exists="replace"` replaces the table if it already exists.
- `index=False` prevents Pandas from writing its row index as an extra database column.
- `chunksize=10000` sends rows in batches of up to 10,000.

The script uses a SQLAlchemy engine and the PostgreSQL driver (`psycopg2`) to connect to `source_db`.

### Important limitation

Using Pandas `to_sql()` does not automatically recreate the complete original relational database design.

Primary keys, foreign keys, indexes and carefully selected database types may need to be created separately.

## 6. Staging: `stage.py`

The staging script follows this general process for each configured table:

1. Read the table from `source_db` using `pd.read_sql()`.
2. Add a `_loaded_at` timestamp.
3. Write the DataFrame into the local PostgreSQL staging schema.
4. Load the DataFrame into BigQuery staging.
5. Wait for the BigQuery load job to finish.

The local PostgreSQL loading operation uses:

```python
df.to_sql(
    table,
    warehouse_engine,
    schema="staging",
    if_exists="replace",
    index=False,
    chunksize=10000,
)
```

The BigQuery loading operation uses a load job with `WRITE_TRUNCATE`.

### What does `WRITE_TRUNCATE` mean?

It replaces the destination table's existing contents with the new load.

The PostgreSQL `if_exists="replace"` approach also replaces the existing table.

Therefore, the current staging approach is a **full-load design**, not an incremental-load design.

### What is `_loaded_at`?

`_loaded_at` records when the pipeline loaded the row into staging.

It is an ingestion timestamp. It does not necessarily represent when the original business event happened or when the source record was last modified.

## 7. Full Loads

A full load copies the complete contents of a source table into its destination every time the pipeline runs.

Imagine photocopying every page in a filing cabinet every morning, even when only two pages have changed.

### Advantages

- Simple to understand and implement.
- Refreshes the destination from the current source contents.
- Useful for small datasets and initial loads.

### Disadvantages

- Reprocesses unchanged records.
- Uses more time, memory, network bandwidth and compute as data grows.
- Replacing tables can affect downstream users and processes.
- Does not automatically preserve previous versions of records.

Lesson 2 introduces incremental loading as an alternative.

## 8. Project Environment

Python scripts run locally on macOS. PostgreSQL runs inside Docker and is exposed to the Mac through port `5440`.

| Setting | Value |
|---|---|
| Docker container | `pg-warehouse` |
| PostgreSQL host | `localhost` |
| PostgreSQL port | `5440` |
| Source database | `source_db` |
| Warehouse database | `warehouse_db` |
| BigQuery project | `olist-warehouse-517209` |
| BigQuery dataset | `staging` |

Check whether PostgreSQL is running:

```bash
docker ps --filter name=pg-warehouse
```

Activate the Python virtual environment:

```bash
source .venv/bin/activate
```

Run the scripts:

```bash
python load_source.py
python stage.py
python verify_counts.py
```

Only treat a step as verified after the command completes successfully and its output has been checked.

The existence of a script does not prove that its pipeline has completed successfully.

## 9. Verification

A basic verification method is to compare row counts between source and staging tables.

For each table, compare:

- Number of rows in `source_db`.
- Number of rows in `warehouse_db.staging`, if the local staging load has completed.
- Number of rows in BigQuery staging, if the cloud load has completed.

Matching row counts are useful evidence, but they do not prove that every value is correct.

Further checks can compare:

- Primary keys.
- Duplicate records.
- Missing values.
- Data types.
- Checksums.

## 10. Limitations and Lessons Learned

- `if_exists="replace"` and BigQuery `WRITE_TRUNCATE` implement replacement-style full loads.
- Full loads are easy to start with but repeat work for unchanged data.
- `_loaded_at` records ingestion time, not source modification time.
- Source, staging and final warehouse environments have different responsibilities.
- Row-count checks are necessary but not sufficient for data-quality verification.

## 11. Exercises

1. Explain the difference between `source_db` and `warehouse_db`.
2. What is the difference between a PostgreSQL database and a schema?
3. What does `if_exists="replace"` do?
4. Why is `_loaded_at` not a reliable way to detect when an order's status changed?
5. If a source table contains five million rows and only 500 rows changed, what work does a full load still perform?

## 12. Key Takeaways

- Extraction moves data from a source into a pipeline.
- Staging is an intermediate landing area, not the final dimensional warehouse.
- `load_source.py` ingests Olist CSV files into PostgreSQL.
- `stage.py` copies complete source tables into local and cloud staging.
- Full loads are straightforward but can become wasteful as data grows.
- Verification must be based on successful execution and checked results.