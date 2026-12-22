-- Q1. How many recruiting interventional oncology trials are there?
SELECT COUNT(DISTINCT s.nct_id) AS recruiting_oncology_trials
FROM ctgov.studies s
JOIN ctgov.browse_conditions bc ON bc.nct_id = s.nct_id
WHERE UPPER(s.study_type) = 'INTERVENTIONAL'
  AND UPPER(s.overall_status) = 'RECRUITING'
  AND bc.downcase_mesh_term = 'neoplasms';

-- Q2. Do oncology trials carry more eligibility criteria than other trials?
WITH recruiting AS (
  SELECT s.nct_id,
         EXISTS (SELECT 1 FROM ctgov.browse_conditions bc
                 WHERE bc.nct_id = s.nct_id
                   AND bc.downcase_mesh_term = 'neoplasms') AS is_oncology
  FROM ctgov.studies s
  WHERE UPPER(s.study_type) = 'INTERVENTIONAL'
    AND UPPER(s.overall_status) = 'RECRUITING'
),
counts AS (
  SELECT r.is_oncology,
         (SELECT COUNT(*)
          FROM regexp_matches(e.criteria, '(^|\n)\s*(\*|-|\d+\.)\s', 'g')) AS n_criteria
  FROM recruiting r
  JOIN ctgov.eligibilities e ON e.nct_id = r.nct_id
)
SELECT is_oncology,
       COUNT(*) AS trials,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY n_criteria) AS median_criteria,
       ROUND(AVG(n_criteria), 1) AS mean_criteria
FROM counts
GROUP BY is_oncology;

-- Q3. How often do hard-to-verify criterion types appear in oncology trials?
WITH onc AS (
  SELECT DISTINCT s.nct_id
  FROM ctgov.studies s
  JOIN ctgov.browse_conditions bc ON bc.nct_id = s.nct_id
  WHERE UPPER(s.study_type) = 'INTERVENTIONAL'
    AND UPPER(s.overall_status) = 'RECRUITING'
    AND bc.downcase_mesh_term = 'neoplasms'
)
SELECT COUNT(*) AS trials,
  ROUND(100.0 * AVG((e.criteria ~* 'ecog|karnofsky|performance status')::int), 1) AS pct_performance_status,
  ROUND(100.0 * AVG((e.criteria ~* '\y(egfr|alk|her2|pd-l1|kras|braf|brca|msi)\y|biomarker|mutation')::int), 1) AS pct_biomarker,
  ROUND(100.0 * AVG((e.criteria ~* 'prior (line|regimen|therap|treatment)|lines? of (systemic )?therapy')::int), 1) AS pct_prior_therapy,
  ROUND(100.0 * AVG((e.criteria ~* 'washout|within \d+ (days|weeks)')::int), 1) AS pct_time_window,
  ROUND(100.0 * AVG((e.criteria ~* 'brain metasta|cns metasta')::int), 1) AS pct_brain_mets,
  ROUND(100.0 * AVG((e.criteria ~* 'recist|measurable disease')::int), 1) AS pct_measurable_disease,
  ROUND(100.0 * AVG((e.criteria ~* 'neutrophil|\yanc\y|platelet|creatinine|bilirubin')::int), 1) AS pct_lab_values
FROM onc
JOIN ctgov.eligibilities e ON e.nct_id = onc.nct_id;
