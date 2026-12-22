# Run from a folder containing data/ with the Olist CSVs. Part 1 runs olist_queries.sql; part 2 runs the fair-window test.
import duckdb, sys
con = duckdb.connect()
for t, f in [('orders','olist_orders_dataset'),('customers','olist_customers_dataset'),('order_items','olist_order_items_dataset'),('reviews','olist_order_reviews_dataset')]:
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('data/{f}.csv', header=true)")
sql = open('queries.sql').read()
stmts = [s.strip() for s in sql.split(';') if 'SELECT' in s]
for i, s in enumerate(stmts, 1):
    df = con.execute(s).df()
    df.to_csv(f'q{i}.csv', index=False)
    print(f'--- Q{i}'); print(df.to_string(index=False))
import duckdb
from scipy.stats import chi2_contingency
con = duckdb.connect()
for t, f in [('orders','olist_orders_dataset'),('customers','olist_customers_dataset')]:
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('data/{f}.csv', header=true)")
print(con.execute("SELECT MAX(order_purchase_timestamp) FROM orders WHERE order_status='delivered'").fetchone())
# Fair comparison: first orders placed Jan 2017 - Feb 2018, repeat within 180 days
q = """
WITH co AS (
  SELECT c.customer_unique_id, o.order_purchase_timestamp AS ts, o.order_status,
         CAST(o.order_delivered_customer_date AS DATE) > CAST(o.order_estimated_delivery_date AS DATE) AS is_late,
         ROW_NUMBER() OVER (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp) AS n
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled','unavailable')),
f AS (SELECT * FROM co WHERE n = 1 AND order_status='delivered' AND is_late IS NOT NULL
        AND ts >= '2017-01-01' AND ts < '2018-03-01'),
r AS (SELECT f.customer_unique_id, f.is_late,
        MAX(CASE WHEN co.n > 1 AND co.ts <= f.ts + INTERVAL 180 DAY THEN 1 ELSE 0 END) AS rep
      FROM f JOIN co USING (customer_unique_id) GROUP BY 1,2)
SELECT is_late, COUNT(*) AS customers, SUM(rep) AS repeaters, ROUND(100.0*AVG(rep),2) AS pct FROM r GROUP BY 1 ORDER BY 1"""
df = con.execute(q).df(); print(df.to_string(index=False))
t = [[int(r.repeaters), int(r.customers - r.repeaters)] for r in df.itertuples()]
chi2, p, _, _ = chi2_contingency(t); print('chi2', round(chi2,2), 'p', p)
# Q2 original test
t2 = [[164, 6351-164],[2663, 86944-2663]]; chi2, p, _, _ = chi2_contingency(t2); print('Q2 all-time chi2', round(chi2,2), 'p', p)
# Late share by month (does lateness cluster in time?)
print(con.execute("""SELECT DATE_TRUNC('month', order_purchase_timestamp) m,
  ROUND(100.0*AVG(CASE WHEN CAST(order_delivered_customer_date AS DATE) > CAST(order_estimated_delivery_date AS DATE) THEN 1 ELSE 0 END),1) late_pct, COUNT(*) n
  FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-09-01' GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
