# Catching allergy-shot billing denials before claims go out

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/allergy-shot-claim-checker/

Allergen immunotherapy preparation (CPT 95165) is billed under different unit rules by almost every US payer (Medicare: 1 unit = 1 cc, max 10 per vial, 30 per day; commercial plans cap units per year or period). This prototype checks a claim against the payer rule and paperwork before submission, and estimates the value to a clinic.

On 320 made-up patients, it flagged 71 claims (22%) before submission. The ROI calculator uses public benchmarks (11.65% initial denial rate in 2025; $57.23 per appeal) plus clinic inputs.

**Files:** `unit_checker.py` (Python prototype, synthetic data), `pilot_roi_model.xlsx` (ROI model and pilot scorecard). Payer rules come from public policies and must be checked against current versions before use.
