# A morning agent that flags medicine orders at risk of arriving late

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/late-order-early-warning/

Prototype for an online specialty pharmacy: every morning, check open orders against five delay rules (unverified prescriptions, stock-outs, supplier waits, cold-chain parcels without scans, hard-to-reach next-day promises) and send each owner their list. Rules stay in plain code; an LLM would only write the message.

**Files:** `delay_agent.py` (Python, made-up data).
