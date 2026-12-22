# Making AI trial-matching checkable: a criterion review queue

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/trial-eligibility-review/

SQL on all 11,721 recruiting interventional oncology trials in ClinicalTrials.gov (AACT): a median of 19 eligibility criteria vs 12 for other trials. The most common criteria (performance status, time windows) are the hardest to read from structured data.

The prototype is a criterion-level review screen for AI-matched candidates: evidence beside each criterion, freshness flags, bulk-accept only for clearly met items, and logged overrides.

**Files:** `queries.sql` (PostgreSQL on AACT). Data: [AACT](https://aact.ctti-clinicaltrials.org/).
