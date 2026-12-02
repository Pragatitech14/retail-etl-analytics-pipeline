-- Star schema: 1 fact table + 4 dimension tables
-- Run order: this file is executed automatically by src/etl_pipeline.py

DROP TABLE IF EXISTS fact_sales   CASCADE;
DROP TABLE IF EXISTS dim_customer CASCADE;
DROP TABLE IF EXISTS dim_product  CASCADE;
DROP TABLE IF EXISTS dim_location CASCADE;
DROP TABLE IF EXISTS dim_date     CASCADE;

CREATE TABLE dim_customer (
    customer_key  SERIAL PRIMARY KEY,
    customer_id   VARCHAR(20)  NOT NULL UNIQUE,
    customer_name VARCHAR(100) NOT NULL,
    gender        VARCHAR(10),
    age           SMALLINT,
    age_group     VARCHAR(10),
    email         VARCHAR(150)
);

CREATE TABLE dim_product (
    product_key   SERIAL PRIMARY KEY,
    product_id    VARCHAR(20)  NOT NULL UNIQUE,
    product_name  VARCHAR(100) NOT NULL,
    category      VARCHAR(50)  NOT NULL,
    sub_category  VARCHAR(50)
);

CREATE TABLE dim_location (
    location_key  SERIAL PRIMARY KEY,
    city          VARCHAR(50) NOT NULL,
    state         VARCHAR(50) NOT NULL,
    region        VARCHAR(20) NOT NULL,
    UNIQUE (city, state)
);

CREATE TABLE dim_date (
    date_key      INT PRIMARY KEY,          -- yyyymmdd, e.g. 20240315
    full_date     DATE NOT NULL UNIQUE,
    day           SMALLINT NOT NULL,
    month         SMALLINT NOT NULL,
    month_name    VARCHAR(12) NOT NULL,
    quarter       SMALLINT NOT NULL,
    year          SMALLINT NOT NULL,
    day_name      VARCHAR(12) NOT NULL,
    is_weekend    BOOLEAN NOT NULL
);

CREATE TABLE fact_sales (
    sale_id         SERIAL PRIMARY KEY,
    order_id        VARCHAR(20) NOT NULL UNIQUE,
    date_key        INT NOT NULL REFERENCES dim_date(date_key),
    customer_key    INT NOT NULL REFERENCES dim_customer(customer_key),
    product_key     INT NOT NULL REFERENCES dim_product(product_key),
    location_key    INT NOT NULL REFERENCES dim_location(location_key),
    quantity        INT NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    discount_pct    NUMERIC(5,2)  NOT NULL DEFAULT 0,
    gross_amount    NUMERIC(14,2) NOT NULL,
    discount_amount NUMERIC(14,2) NOT NULL,
    net_amount      NUMERIC(14,2) NOT NULL,
    payment_mode    VARCHAR(20)
);

CREATE INDEX idx_fact_date     ON fact_sales(date_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_product  ON fact_sales(product_key);
CREATE INDEX idx_fact_location ON fact_sales(location_key);
