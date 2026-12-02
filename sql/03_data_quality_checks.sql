-- Reference copy of the data-quality checks (src/data_quality.py runs the same logic).
-- Every check should return 0 rows / 0 violations.

-- 1. Orphan foreign keys (referential integrity)
SELECT COUNT(*) AS orphan_customers FROM fact_sales f LEFT JOIN dim_customer d USING (customer_key) WHERE d.customer_key IS NULL;
SELECT COUNT(*) AS orphan_products  FROM fact_sales f LEFT JOIN dim_product  d USING (product_key)  WHERE d.product_key  IS NULL;
SELECT COUNT(*) AS orphan_locations FROM fact_sales f LEFT JOIN dim_location d USING (location_key) WHERE d.location_key IS NULL;
SELECT COUNT(*) AS orphan_dates     FROM fact_sales f LEFT JOIN dim_date     d USING (date_key)     WHERE d.date_key     IS NULL;

-- 2. Duplicate business keys
SELECT order_id, COUNT(*) FROM fact_sales GROUP BY order_id HAVING COUNT(*) > 1;

-- 3. Measure consistency: net = gross - discount
SELECT COUNT(*) AS bad_amounts FROM fact_sales WHERE ABS(gross_amount - discount_amount - net_amount) > 0.01;
