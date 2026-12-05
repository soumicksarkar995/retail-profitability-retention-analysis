-- Run these queries against outputs/retail_demo.sqlite.
-- Amounts are simulated INR; results are descriptive, not causal.

-- 1) Monthly revenue, costs, contribution profit, and margin.
WITH order_lines AS (
    SELECT d.month,
           f.order_id,
           f.customer_id,
           f.gross_sales,
           f.discount_amount,
           f.net_sales,
           f.cogs,
           f.fulfillment_cost,
           f.channel_fee,
           f.contribution_profit
    FROM fact_sales AS f
    JOIN dim_date AS d ON d.date = f.order_date
)
SELECT month,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(DISTINCT customer_id) AS active_customers,
       ROUND(SUM(gross_sales), 2) AS gross_sales,
       ROUND(SUM(discount_amount), 2) AS discount_amount,
       ROUND(SUM(net_sales), 2) AS net_sales,
       ROUND(SUM(cogs), 2) AS cogs,
       ROUND(SUM(fulfillment_cost), 2) AS fulfillment_cost,
       ROUND(SUM(channel_fee), 2) AS channel_fee,
       ROUND(SUM(contribution_profit), 2) AS contribution_profit,
       ROUND(1.0 * SUM(contribution_profit) / NULLIF(SUM(net_sales), 0), 4) AS contribution_margin_pct
FROM order_lines
GROUP BY month
ORDER BY month;

-- 2) Category economics. Revenue-leading and profit-leading categories may differ.
SELECT p.category,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.quantity) AS units,
       ROUND(SUM(f.net_sales), 2) AS net_sales,
       ROUND(SUM(f.contribution_profit), 2) AS contribution_profit,
       ROUND(1.0 * SUM(f.contribution_profit) / NULLIF(SUM(f.net_sales), 0), 4) AS contribution_margin_pct,
       ROUND(1.0 * SUM(f.discount_amount) / NULLIF(SUM(f.gross_sales), 0), 4) AS average_discount_pct
FROM fact_sales AS f
JOIN dim_product AS p ON p.product_id = f.product_id
GROUP BY p.category
ORDER BY net_sales DESC;

-- 3) Descriptive discount-band comparison. Product/channel mix is not controlled for.
SELECT CASE
           WHEN discount_pct = 0 THEN '0%'
           WHEN discount_pct <= 0.10 THEN '1-10%'
           WHEN discount_pct <= 0.20 THEN '10-20%'
           ELSE '20%+'
       END AS discount_band,
       COUNT(*) AS sales_lines,
       COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(net_sales), 2) AS net_sales,
       ROUND(SUM(contribution_profit), 2) AS contribution_profit,
       ROUND(1.0 * SUM(contribution_profit) / NULLIF(SUM(net_sales), 0), 4) AS contribution_margin_pct
FROM fact_sales
GROUP BY discount_band
ORDER BY CASE discount_band WHEN '0%' THEN 1 WHEN '1-10%' THEN 2 WHEN '10-20%' THEN 3 ELSE 4 END;

-- 4) Monthly retention by first-order cohort (calendar-month offsets; month 0 is acquisition month).
WITH customer_months AS (
    SELECT DISTINCT customer_id, date(order_date, 'start of month') AS active_month
    FROM fact_sales
), cohorts AS (
    SELECT customer_id, MIN(active_month) AS cohort_month
    FROM customer_months
    GROUP BY customer_id
), cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
), activity AS (
    SELECT cm.customer_id,
           c.cohort_month,
           ((CAST(strftime('%Y', cm.active_month) AS INTEGER) * 12 + CAST(strftime('%m', cm.active_month) AS INTEGER))
            - (CAST(strftime('%Y', c.cohort_month) AS INTEGER) * 12 + CAST(strftime('%m', c.cohort_month) AS INTEGER))) AS months_since_first_order
    FROM customer_months AS cm
    JOIN cohorts AS c ON c.customer_id = cm.customer_id
)
SELECT a.cohort_month,
       a.months_since_first_order,
       COUNT(DISTINCT a.customer_id) AS active_customers,
       cs.cohort_size,
       ROUND(1.0 * COUNT(DISTINCT a.customer_id) / NULLIF(cs.cohort_size, 0), 4) AS retention_pct
FROM activity AS a
JOIN cohort_sizes AS cs ON cs.cohort_month = a.cohort_month
WHERE a.months_since_first_order BETWEEN 0 AND 6
GROUP BY a.cohort_month, a.months_since_first_order, cs.cohort_size
ORDER BY a.cohort_month, a.months_since_first_order;

-- 5) Top products by net sales and contribution profit.
SELECT p.product_id,
       p.product_name,
       p.category,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.quantity) AS units,
       ROUND(SUM(f.net_sales), 2) AS net_sales,
       ROUND(SUM(f.contribution_profit), 2) AS contribution_profit
FROM fact_sales AS f
JOIN dim_product AS p ON p.product_id = f.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY net_sales DESC
LIMIT 20;

