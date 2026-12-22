-- Fraud data read: PaySim (6,362,620 simulated mobile-money transactions, 744 hourly steps)
-- Engine: DuckDB. Author: Surabhi H N

CREATE OR REPLACE TABLE tx AS
SELECT * FROM read_csv_auto('PS_20174392719_1491204439457_log.csv');

-- Transfers and cash-outs only (the only types with any fraud), with derived features
CREATE OR REPLACE VIEW tc AS
SELECT *,
       step % 24                                    AS hr,      -- hour of day
       (oldbalanceOrg > 0 AND amount = oldbalanceOrg) AS xdrain  -- empties the whole balance
FROM tx
WHERE type IN ('TRANSFER', 'CASH_OUT');

-- Q1 DESCRIPTIVE: volume, fraud rate and fraud value by type
SELECT type,
       COUNT(*)                         AS n,
       SUM(isFraud)                     AS fraud,
       ROUND(100.0 * AVG(isFraud), 3)   AS fraud_pct,
       ROUND(SUM(amount * isFraud))     AS fraud_value
FROM tx GROUP BY type ORDER BY n DESC;

-- Q2 DESCRIPTIVE: how much fraud does the existing flag (transfers > 200K) catch?
SELECT SUM(isFlaggedFraud) AS flagged, SUM(isFlaggedFraud * isFraud) AS flagged_fraud, SUM(isFraud) AS all_fraud
FROM tx;

-- Q3 DIAGNOSTIC: fraud by hour of day (fraud count is flat; genuine volume is not)
SELECT hr, COUNT(*) AS n, SUM(isFraud) AS fraud, ROUND(100.0 * AVG(isFraud), 2) AS fraud_pct
FROM tc GROUP BY hr ORDER BY hr;

-- Q4 DIAGNOSTIC: does fraud empty the account?
SELECT isFraud, COUNT(*) AS n, ROUND(100.0 * AVG(xdrain::INT), 2) AS pct_full_drain
FROM tc GROUP BY isFraud;

-- Q5 DIAGNOSTIC: take-over pattern = fraud transfer, then a fraud cash-out of the same amount in the same hour
WITH t AS (SELECT * FROM tc WHERE isFraud = 1 AND type = 'TRANSFER'),
     c AS (SELECT * FROM tc WHERE isFraud = 1 AND type = 'CASH_OUT')
SELECT COUNT(*) AS fraud_transfers,
       SUM(CASE WHEN EXISTS (SELECT 1 FROM c WHERE c.step = t.step AND c.amount = t.amount) THEN 1 ELSE 0 END) AS cashed_out_same_hour
FROM t;

-- Q6 DATA CHECK: simulator artifacts (would make any model look perfect)
SELECT type, isFraud,
       ROUND(100.0 * AVG((oldbalanceDest = 0 AND newbalanceDest = 0 AND amount > 0)::INT), 1) AS pct_receiver_balance_unchanged
FROM tc GROUP BY type, isFraud ORDER BY type, isFraud;

-- Q7 PRESCRIPTIVE: candidate rules -> fraud caught, value caught, genuine transactions in the rule's bucket
SELECT rule,
       SUM(isFraud)                AS fraud_caught,
       SUM(amount * isFraud)       AS fraud_value_caught,
       COUNT(*) - SUM(isFraud)     AS genuine_hit_in_data
FROM (
  SELECT 'A today''s flag' AS rule, * FROM tc WHERE isFlaggedFraud = 1
  UNION ALL SELECT 'B full drain, 12am-8am', * FROM tc WHERE xdrain AND hr BETWEEN 0 AND 7
  UNION ALL SELECT 'C full drain, 8am-12am', * FROM tc WHERE xdrain AND hr BETWEEN 8 AND 23
  UNION ALL SELECT 'D full drain, any hour', * FROM tc WHERE xdrain
) GROUP BY rule ORDER BY rule;

-- Q8 STRESS TEST input: genuine transactions in each time bucket
-- (the data has zero genuine full drains, which is unrealistic; assume 1% of genuine ones are)
SELECT CASE WHEN hr BETWEEN 0 AND 7 THEN 'night' ELSE 'day' END AS bucket,
       COUNT(*) - SUM(isFraud) AS genuine
FROM tc GROUP BY 1;
