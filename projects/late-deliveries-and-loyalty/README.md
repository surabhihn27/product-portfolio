# Do late deliveries cost a marketplace its customers?

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/late-deliveries-and-loyalty/

On 99,441 orders from the public Olist marketplace dataset: orders 8+ days late average 1.7 stars vs 4.3 on time.

I first found that late customers come back less (2.58% vs 3.06%, p = 0.03), then retracted it: late orders cluster in early 2018, so those customers had less time to return. With a fair 180-day window it is 2.70% vs 3.19%, p = 0.11.

**Files:** `queries.sql` (DuckDB), `analysis.py` (Python, chi-square). Data: [Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
