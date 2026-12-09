# Olist Data Engineering & Data Mining Project

## 1. Project Overview

This project implements an end-to-end data engineering and data mining pipeline using the Brazilian Olist e-commerce dataset.

The objective is to learn and practically implement the processes involved in transforming raw data into structured, analytical datasets that can support business intelligence and machine learning.

The project covers:

- Database management
- ETL and ELT processes
- Data extraction and staging
- Full and incremental data loading
- Data profiling and cleaning
- Data warehouse design
- Dimensional modelling
- OLAP operations
- Exploratory data analysis
- Data mining and machine learning
- Pipeline automation

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and pipeline development |
| Pandas | Data manipulation |
| PostgreSQL | Relational database and local warehouse |
| SQLAlchemy | Python database connectivity |
| Docker | Running PostgreSQL in a container |
| BigQuery | Cloud data warehouse |
| Google Cloud | Cloud infrastructure |
| Scikit-learn | Machine learning |
| Matplotlib | Data visualisation |

## 3. Dataset

The project uses the Olist Brazilian E-Commerce Public Dataset.

The dataset contains information about:

- Customers
- Orders
- Order items
- Payments
- Reviews
- Products
- Sellers
- Geolocation
- Product category translations

The original CSV files are stored in:

`data/olist/`

## 4. Project Architecture

The project follows this planned data flow:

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

The PostgreSQL staging environment is intended to use the `staging` schema inside `warehouse_db`. BigQuery uses the `staging` dataset.

The architecture will evolve as the project progresses.

## 5. Project Structure

```text
warehouse-project/
│
├── data/
│   └── olist/
│
├── docs/
│   ├── lessons/
│   ├── architecture/
│   └── diagrams/
│
├── load_source.py
├── stage.py
├── incremental_orders.py
├── verify_counts.py
├── requirements.txt
└── README.md
```

## 6. Infrastructure and Environment

### Local development

Python scripts run locally on macOS using a Python virtual environment.

Activate it with:

```bash
source .venv/bin/activate
```

### PostgreSQL

PostgreSQL runs inside Docker rather than as a native macOS service.

| Setting | Value |
|---|---|
| Docker container | `pg-warehouse` |
| Host | `localhost` |
| Exposed port | `5440` |
| Source database | `source_db` |
| Warehouse database | `warehouse_db` |

Check whether the PostgreSQL container is running:

```bash
docker ps --filter name=pg-warehouse
```

Python connects to PostgreSQL through the exposed host port.

### BigQuery

| Setting | Value |
|---|---|
| Google Cloud project | `olist-warehouse-517209` |
| Dataset | `staging` |

## 7. Implemented Components and Progress

### Phase 0: Environment Setup

- [x] Google BigQuery project configured.
- [x] Google Cloud CLI configured.
- [x] Python virtual environment created.
- [x] PostgreSQL running through Docker.
- [x] Olist source database populated.

### Phase 1: Extraction and Staging

- [x] Initial CSV ingestion script (`load_source.py`).
- [ ] Extract source tables into local staging.
- [ ] Load source tables into BigQuery staging.
- [ ] Verify row counts across environments.

### Phase 2: Incremental Loading

- [x] Incremental loading concepts studied.
- [ ] Simulate source record update timestamps (`updated_at`).
- [ ] Implement watermarks and run logging.
- [ ] Implement lookback windows.
- [ ] Implement upserts to prevent duplicate records.
- [ ] Test incremental loads using simulated dates.

**Current focus:** Developing and testing incremental loading using `incremental_orders.py`.

The existing `stage.py` represents a full-load approach: it reads complete source tables and replaces the corresponding staging tables. Incremental loading is being developed separately so that the two approaches can be compared.

### Future Phases

- Data profiling and cleaning.
- Data transformation and feature engineering.
- Dimensional modelling.
- Fact and dimension tables.
- OLAP analysis.
- Exploratory data analysis.
- Data mining and machine learning.
- Pipeline automation and testing.
- Final documentation.

## 8. Running the Project

Activate the Python virtual environment:

```bash
source .venv/bin/activate
```

Check that PostgreSQL is running:

```bash
docker ps --filter name=pg-warehouse
```

Load the original CSV files into PostgreSQL:

```bash
python load_source.py
```

Run the full-load staging pipeline:

```bash
python stage.py
```

Verify data counts:

```bash
python verify_counts.py
```

The incremental loader is under development and should only be run once its required source and warehouse structures have been configured.

## 9. Learning Objectives

By completing this project, the aim is to understand how data moves through a modern analytical data platform.

The emphasis is not only on producing working code, but also on understanding:

- Database and data warehouse concepts.
- ETL and ELT architectures.
- Data loading strategies.
- Data quality and transformation.
- Analytical modelling.
- Data mining algorithms.
- Machine learning workflows.
- Pipeline reliability and automation.

## 10. Project Status

The project has completed its initial environment setup and source database ingestion.

The current learning phase is **Lesson 2: Incremental Loads**.

The pipeline is being developed progressively, with each lesson introducing a data engineering or data mining concept and applying it to the Olist dataset.

This README will be updated as the project develops.