# Catching account-takeover fraud in mobile money

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/fraud-takeover-rules/

Fraud in the public PaySim dataset (6.36M simulated mobile-money transactions) is one move: take over an account, empty it, cash out within the hour. The existing rule (transfers above 200K) catches 0.2% of it.

**What I did:** SQL in DuckDB to find the pattern, then rules built on it, stress-tested because the data has no genuine full drains (a simulator artefact).

**Key findings:** 97.6% of fraud moves the whole balance; 99.5% of fraud transfers are cashed out the same hour; 8.5% of night transactions are fraud vs 0.20% by day.

**Key choice:** I ignored the strongest-looking signal (receiver balances stuck at 0) because it is simulator bookkeeping, and made the false-positive assumption a slider in the demo.

**Files:** `fraud_queries.sql`, `fraud_analysis.py`. Data: [PaySim on Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1) (not included; too large).
