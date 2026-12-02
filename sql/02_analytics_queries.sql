-- ============================================================================
-- Analytical queries: RANK, LAG and subqueries on the retail star schema
-- ============================================================================

-- Q1. Top 3 products by revenue within each category  (RANK window function)
SELECT category, product_name, total_revenue, revenue_rank
FROM (
    SELECT p.category,
           p.product_name,
           SUM(f.net_amount)                                              AS total_revenue,
           RANK() OVER (PARTITION BY p.category ORDER BY SUM(f.net_amount) DESC) AS revenue_rank
    FROM fact_sales f
    JOIN dim_product p ON p.product_key = f.product_key
    GROUP BY p.category, p.product_name
) ranked
WHERE revenue_rank <= 3
ORDER BY category, revenue_rank;

-- Q2. Overall top 10 products by revenue  (RANK)
SELECT RANK() OVER (ORDER BY SUM(f.net_amount) DESC) AS overall_rank,
       p.product_name, p.category,
       SUM(f.quantity)   AS units_sold,
       SUM(f.net_amount) AS total_revenue
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_name, p.category
ORDER BY overall_rank
LIMIT 10;

-- Q3. Monthly revenue with month-over-month growth %  (LAG)
WITH monthly AS (
    SELECT d.year, d.month, d.month_name,
           SUM(f.net_amount) AS revenue
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year, d.month, d.month_name
)
SELECT year, month, month_name, ROUND(revenue, 2) AS revenue,
       ROUND(LAG(revenue) OVER (ORDER BY year, month), 2) AS prev_month_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year, month))
             / NULLIF(LAG(revenue) OVER (ORDER BY year, month), 0), 2) AS mom_growth_pct
FROM monthly
ORDER BY year, month;

-- Q4. Customers whose total spend is above the average customer spend  (subquery)
SELECT c.customer_id, c.customer_name,
       COUNT(*)            AS orders,
       SUM(f.net_amount)   AS total_spent
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.customer_id, c.customer_name
HAVING SUM(f.net_amount) > (
    SELECT AVG(customer_total)
    FROM (SELECT SUM(net_amount) AS customer_total
          FROM fact_sales
          GROUP BY customer_key) per_customer
)
ORDER BY total_spent DESC
LIMIT 20;

-- Q5. Region revenue share and rank of each city inside its region  (RANK + subquery)
SELECT l.region, l.city,
       SUM(f.net_amount) AS city_revenue,
       RANK() OVER (PARTITION BY l.region ORDER BY SUM(f.net_amount) DESC) AS rank_in_region,
       ROUND(100.0 * SUM(f.net_amount) / (SELECT SUM(net_amount) FROM fact_sales), 2) AS pct_of_total
FROM fact_sales f
JOIN dim_location l ON l.location_key = f.location_key
GROUP BY l.region, l.city
ORDER BY l.region, rank_in_region;

-- Q6. Revenue by quarter and payment mode
SELECT d.year, d.quarter, f.payment_mode, ROUND(SUM(f.net_amount), 2) AS revenue
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year, d.quarter, f.payment_mode
ORDER BY d.year, d.quarter, revenue DESC;
