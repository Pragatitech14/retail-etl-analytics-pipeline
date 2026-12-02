# Retail ETL & Analytics Pipeline

An end-to-end data engineering project: a **Pandas ETL pipeline** that cleans a 10K-row retail dataset and loads it into a **PostgreSQL star schema** (1 fact + 4 dimension tables), followed by **analytical SQL** (RANK, LAG, subqueries), **automated data-quality checks**, and **Matplotlib** visualizations.

**Tech stack:** Python · Pandas · PostgreSQL · SQLAlchemy · Matplotlib

---

## Architecture

```
 retail_sales_raw.csv (10,000 rows)
          │
          ▼
 ┌──────────────────┐   clean, dedupe, validate,   ┌───────────────────────────┐
 │ EXTRACT (Pandas) │ ───► derive measures  ─────► │ LOAD → PostgreSQL         │
 └──────────────────┘      (TRANSFORM)             │ star schema (1 fact + 4)  │
                                                   └─────────────┬─────────────┘
                                   ┌─────────────────────────────┼───────────────────────┐
                                   ▼                             ▼                       ▼
                         Data-quality checks           Analytical SQL queries     Matplotlib charts
                    (reconciliation + integrity)     (RANK / LAG / subqueries)   (outputs/charts/)
```

## Star schema

```mermaid
erDiagram
    fact_sales }o--|| dim_customer : customer_key
    fact_sales }o--|| dim_product  : product_key
    fact_sales }o--|| dim_location : location_key
    fact_sales }o--|| dim_date     : date_key
    fact_sales {
        int sale_id PK
        varchar order_id UK
        int date_key FK
        int customer_key FK
        int product_key FK
        int location_key FK
        int quantity
        numeric unit_price
        numeric discount_pct
        numeric gross_amount
        numeric discount_amount
        numeric net_amount
        varchar payment_mode
    }
    dim_customer { int customer_key PK  varchar customer_id  varchar customer_name  varchar gender  smallint age  varchar age_group  varchar email }
    dim_product  { int product_key PK  varchar product_id  varchar product_name  varchar category  varchar sub_category }
    dim_location { int location_key PK  varchar city  varchar state  varchar region }
    dim_date     { int date_key PK  date full_date  smallint day  smallint month  varchar month_name  smallint quarter  smallint year  varchar day_name  boolean is_weekend }
```

## What the pipeline does

| Stage | Details |
|---|---|
| **Extract** | Reads the raw CSV (10,000 rows, 18 columns) |
| **Transform** | Trims whitespace, standardises casing, removes exact duplicates, fills missing categorical values with `Unknown`, parses dates, rejects rows violating business rules (qty ≤ 0, price ≤ 0, missing keys), derives `gross_amount`, `discount_amount`, `net_amount`, `age_group` |
| **Load** | Creates the schema, loads 4 dimensions, resolves surrogate keys, loads the fact table, all in **one transaction** (all-or-nothing) |
| **Validate** | Row-count reconciliation + referential-integrity checks (see below) |
| **Analyse** | 6 SQL queries using `RANK()`, `LAG()` and subqueries |
| **Visualise** | 6 Matplotlib charts saved to `outputs/charts/` |

### Sample run (from `outputs/etl_run_summary.json`)

| Metric | Rows |
|---|---|
| Raw rows extracted | 10,000 |
| Duplicates removed | 147 |
| Invalid rows rejected | 65 |
| **Clean rows loaded to `fact_sales`** | **9,788** |
| `dim_customer` / `dim_product` / `dim_location` / `dim_date` | 1,488 / 20 / 16 / 731 |

## Data quality

`src/data_quality.py` runs 10 checks after every load and exits non-zero if any fails:

- **Row-count reconciliation:** `raw − duplicates − rejected = clean` and `clean = rows in fact_sales`
- **Referential integrity:** no orphan `customer_key`, `product_key`, `location_key`, `date_key` in the fact table
- **Uniqueness:** `order_id` has no duplicates
- **Measure consistency:** `net = gross − discount` on every row
- **Revenue reconciliation:** total net revenue in PostgreSQL equals the total computed in Pandas

## Analytical queries (`sql/02_analytics_queries.sql`)

| # | Question | Technique |
|---|---|---|
| Q1 | Top 3 products by revenue in each category | `RANK() OVER (PARTITION BY …)` |
| Q2 | Overall top 10 products | `RANK()` |
| Q3 | Monthly revenue and month-over-month growth % | `LAG()` + CTE |
| Q4 | Customers spending above the average customer | Nested subquery in `HAVING` |
| Q5 | City rank within region + share of total revenue | `RANK()` + scalar subquery |
| Q6 | Revenue by quarter and payment mode | Aggregation |

## Visualisations

| | |
|---|---|
| ![Top products](outputs/charts/01_top_products.png) | ![Monthly trend](outputs/charts/02_monthly_trend.png) |
| ![MoM growth](outputs/charts/03_mom_growth.png) | ![Category share](outputs/charts/04_category_share.png) |
| ![Top customers](outputs/charts/05_top_customers.png) | ![Region revenue](outputs/charts/06_region_revenue.png) |

## Project structure

```
retail-etl-analytics-pipeline/
├── data/raw/retail_sales_raw.csv     # 10,000-row raw dataset (synthetic, reproducible)
├── sql/
│   ├── 01_schema.sql                 # star schema DDL (PK, FK, CHECK, indexes)
│   ├── 02_analytics_queries.sql      # RANK / LAG / subquery analysis
│   └── 03_data_quality_checks.sql    # reference SQL for the integrity checks
├── src/
│   ├── config.py                     # paths + DB connection
│   ├── generate_data.py              # builds the raw dataset (seed = 42)
│   ├── etl_pipeline.py               # Extract → Transform → Load
│   ├── data_quality.py               # reconciliation + integrity checks
│   ├── run_analytics.py              # runs SQL, exports CSVs
│   └── visualize.py                  # Matplotlib charts
├── outputs/                          # charts, query CSVs, ETL summary, DQ report
├── requirements.txt
└── .env.example
```

## How to run

**Prerequisites:** Python 3.10+, PostgreSQL 14+

```bash
# 1. Clone and install
git clone https://github.com/<your-username>/retail-etl-analytics-pipeline.git
cd retail-etl-analytics-pipeline
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Create the database
psql -U postgres -c "CREATE DATABASE retail_dw;"

# 3. Configure the connection
cp .env.example .env              # then edit .env with your PostgreSQL password

# 4. Run the pipeline (the raw CSV is already included; skip step a to reuse it)
python src/generate_data.py       # a) optional: regenerate the raw dataset
python src/etl_pipeline.py        # b) extract, transform, load
python src/data_quality.py        # c) validate
python src/run_analytics.py       # d) run SQL analysis -> outputs/query_results/
python src/visualize.py           # e) charts -> outputs/charts/
```

## Dataset note

The dataset is **synthetic**, generated by `src/generate_data.py` with a fixed seed so results are reproducible. It deliberately contains duplicates, missing values, inconsistent casing and invalid records so the cleaning logic has real work to do. To use your own data, place a CSV with the same columns at `data/raw/retail_sales_raw.csv`.

## Possible extensions

- Orchestrate with Apache Airflow or cron
- Make loads incremental (upsert on `order_id`) instead of full refresh
- Add a Slowly Changing Dimension (Type 2) for `dim_customer`
- Containerise PostgreSQL + the pipeline with Docker Compose
- Add unit tests (`pytest`) for the transform functions
