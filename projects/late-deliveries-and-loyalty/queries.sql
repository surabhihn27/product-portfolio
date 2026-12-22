-- Olist data read: late deliveries and repeat orders
-- Run in DuckDB (or adapt to PostgreSQL). Tables loaded from the Olist CSVs.

-- Q1. Delivered orders: on-time vs late, and what it does to reviews
WITH delivered AS (
  SELECT o.order_id,
         CAST(o.order_delivered_customer_date AS DATE) AS delivered_date,
         CAST(o.order_estimated_delivery_date AS DATE) AS promised_date,
         DATE_DIFF('day', CAST(o.order_estimated_delivery_date AS DATE),
                          CAST(o.order_delivered_customer_date AS DATE)) AS days_late
  FROM orders o
  WHERE o.order_status = 'delivered'
    AND o.order_delivered_customer_date IS NOT NULL
),
review AS (  -- one review per order: the latest
  SELECT order_id, review_score
  FROM (SELECT order_id, review_score,
               ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC) AS rn
        FROM reviews) WHERE rn = 1
)
SELECT CASE WHEN d.days_late <= 0 THEN '0. On time or early'
            WHEN d.days_late <= 3 THEN '1. 1-3 days late'
            WHEN d.days_late <= 7 THEN '2. 4-7 days late'
            ELSE '3. 8+ days late' END AS delivery_bucket,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_orders,
       ROUND(AVG(r.review_score), 2) AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END), 1) AS pct_1_2_star
FROM delivered d JOIN review r USING (order_id)
GROUP BY 1 ORDER BY 1;

-- Q2. Does a late FIRST order change whether a customer comes back?
WITH cust_orders AS (
  SELECT c.customer_unique_id, o.order_id, o.order_status,
         o.order_purchase_timestamp AS ts,
         CAST(o.order_delivered_customer_date AS DATE) > CAST(o.order_estimated_delivery_date AS DATE) AS is_late,
         ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp) AS order_no,
         COUNT(*) OVER (PARTITION BY c.customer_unique_id) AS total_orders
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled', 'unavailable')
),
first_order AS (
  SELECT * FROM cust_orders
  WHERE order_no = 1 AND order_status = 'delivered' AND is_late IS NOT NULL
)
SELECT CASE WHEN is_late THEN 'First order late' ELSE 'First order on time' END AS first_order,
       COUNT(*) AS customers,
       SUM(CASE WHEN total_orders > 1 THEN 1 ELSE 0 END) AS came_back,
       ROUND(100.0 * AVG(CASE WHEN total_orders > 1 THEN 1 ELSE 0 END), 2) AS repeat_rate_pct
FROM first_order GROUP BY 1 ORDER BY 1;

-- Q3. Cohort view: share of each month's new customers who order again
WITH firsts AS (
  SELECT c.customer_unique_id,
         MIN(o.order_purchase_timestamp) AS first_ts,
         COUNT(*) AS n_orders
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled', 'unavailable')
  GROUP BY 1
)
SELECT DATE_TRUNC('month', first_ts) AS cohort_month,
       COUNT(*) AS new_customers,
       ROUND(100.0 * AVG(CASE WHEN n_orders > 1 THEN 1 ELSE 0 END), 2) AS ever_repeat_pct
FROM firsts
WHERE first_ts >= '2017-01-01' AND first_ts < '2018-07-01'
GROUP BY 1 ORDER BY 1;

-- Q4. Unit economics by state: freight as a share of what the customer pays, and late rate
WITH items AS (
  SELECT oi.order_id, SUM(oi.price) AS price, SUM(oi.freight_value) AS freight
  FROM order_items oi GROUP BY 1
)
SELECT c.customer_state AS state,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(i.freight) / SUM(i.price + i.freight), 1) AS freight_share_pct,
       ROUND(AVG(DATE_DIFF('day', CAST(o.order_purchase_timestamp AS DATE),
                                  CAST(o.order_delivered_customer_date AS DATE))), 1) AS avg_days_to_deliver,
       ROUND(100.0 * AVG(CASE WHEN CAST(o.order_delivered_customer_date AS DATE)
                                 > CAST(o.order_estimated_delivery_date AS DATE) THEN 1 ELSE 0 END), 1) AS late_pct
FROM orders o JOIN customers c USING (customer_id) JOIN items i USING (order_id)
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
GROUP BY 1 HAVING COUNT(*) >= 500
ORDER BY late_pct DESC;
