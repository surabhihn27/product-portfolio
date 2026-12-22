# Fact-checking an AI's answer on COVID deaths

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/ai-answer-fact-check/

A rubric-based evaluation of a general-purpose AI's answer to "which countries were hit hardest by COVID, and did richer or poorer countries fare worse?". Score: 3/5. Most numbers were right, but it never computed rates, ranked on confirmed deaths (which reward good counting), and made one arithmetic error (Peru vs India: 17.6x, not 6.6x).

Computed properly, lower-middle-income countries had the highest excess-death rate (~230 per 100k vs ~179 in high-income countries) and recorded only ~1 in 7.5 of those deaths.

**Files:** `rates.py`. Data: [OWID COVID-19](https://github.com/owid/covid-19-data), [The Economist excess deaths](https://github.com/TheEconomist/covid-19-the-economist-global-excess-deaths-model), WHO (May 2022).
