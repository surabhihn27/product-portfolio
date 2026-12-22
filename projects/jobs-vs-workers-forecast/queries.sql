-- Demand vs supply by job segment: US job openings (JOLTS) vs unemployed by last industry (CPS)
-- Engine: DuckDB (same SQL runs on Presto/Trino with minor function-name changes)
-- Source: FRED, not seasonally adjusted, thousands, monthly. Author: Surabhi H N

-- 1. Raw series, long format
CREATE OR REPLACE TABLE raw AS
SELECT regexp_extract(filename, '([A-Z0-9]+)\.csv', 1) AS series_id,
       CAST(observation_date AS DATE)                AS month,
       TRY_CAST(value AS DOUBLE)                     AS value
FROM read_csv('data/*.csv', filename = true, header = true,
              columns = {'observation_date': 'VARCHAR', 'value': 'VARCHAR'});

-- 2. Map series to six segments (demand = openings, supply = unemployed from that industry)
CREATE OR REPLACE TABLE series_map (series_id VARCHAR, segment VARCHAR, side VARCHAR);
INSERT INTO series_map VALUES
 ('JTU2300JOL',   'Construction',                   'demand'),
 ('JTU3000JOL',   'Manufacturing',                  'demand'),
 ('JTU4000JOL',   'Trade, transport & utilities',   'demand'),
 ('JTU540099JOL', 'Professional & business services','demand'),
 ('JTU6000JOL',   'Education & health',             'demand'),
 ('JTU7000JOL',   'Leisure & hospitality',          'demand'),
 ('LNU03032231',  'Construction',                   'supply'),
 ('LNU03032232',  'Manufacturing',                  'supply'),
 ('LNU03032235',  'Trade, transport & utilities',   'supply'),  -- wholesale & retail
 ('LNU03032236',  'Trade, transport & utilities',   'supply'),  -- transport & utilities
 ('LNU03032239',  'Professional & business services','supply'),
 ('LNU03032240',  'Education & health',             'supply'),
 ('LNU03032241',  'Leisure & hospitality',          'supply');

-- 3. Panel: one row per segment-month, with the Oct-2025 CPS gap (US government shutdown,
--    survey not run) filled by the average of the neighbouring months, and flagged
CREATE OR REPLACE TABLE panel AS
WITH seg AS (                                   -- sum series within a segment and side
  SELECT m.segment, r.month,
         SUM(r.value) FILTER (WHERE m.side = 'demand') AS openings,
         SUM(r.value) FILTER (WHERE m.side = 'supply') AS unemployed_raw,
         COUNT(r.value) FILTER (WHERE m.side = 'supply') AS supply_series_present,
         COUNT(*)       FILTER (WHERE m.side = 'supply') AS supply_series_expected
  FROM raw r JOIN series_map m USING (series_id)
  WHERE r.month >= DATE '2000-12-01'
  GROUP BY 1, 2
),
filled AS (                                     -- gap fill with LAG/LEAD
  SELECT *,
         CASE WHEN supply_series_present < supply_series_expected
              THEN (LAG(unemployed_raw)  OVER w + LEAD(unemployed_raw) OVER w) / 2
              ELSE unemployed_raw END AS unemployed,
         supply_series_present < supply_series_expected AS supply_imputed
  FROM seg
  WINDOW w AS (PARTITION BY segment ORDER BY month)
)
SELECT segment, month, openings, unemployed, supply_imputed,
       openings / unemployed AS tightness             -- openings per unemployed candidate
FROM filled
WHERE month <= DATE '2026-11-01';

-- 4. Trend view: 12-month rolling tightness, YoY change, and pre-COVID baseline
WITH roll AS (
  SELECT segment, month,
         SUM(openings)   OVER w12 / NULLIF(SUM(unemployed) OVER w12, 0) AS tightness_12m,
         openings / NULLIF(LAG(openings, 12) OVER (PARTITION BY segment ORDER BY month), 0) - 1 AS openings_yoy,
         unemployed / NULLIF(LAG(unemployed, 12) OVER (PARTITION BY segment ORDER BY month), 0) - 1 AS unemployed_yoy
  FROM panel
  WINDOW w12 AS (PARTITION BY segment ORDER BY month ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)
),
baseline AS (
  SELECT segment, SUM(openings) / SUM(unemployed) AS tightness_2017_19
  FROM panel WHERE month BETWEEN DATE '2017-01-01' AND DATE '2019-12-01'
  GROUP BY 1
)
SELECT r.segment, r.month, ROUND(r.tightness_12m, 2) AS tightness_12m,
       ROUND(b.tightness_2017_19, 2) AS pre_covid,
       ROUND(100 * r.openings_yoy, 1) AS openings_yoy_pct,
       ROUND(100 * r.unemployed_yoy, 1) AS unemployed_yoy_pct,
       RANK() OVER (PARTITION BY r.month ORDER BY r.tightness_12m DESC) AS tightest_rank
FROM roll r JOIN baseline b USING (segment)
WHERE r.month = DATE '2026-10-01'
ORDER BY tightest_rank;
