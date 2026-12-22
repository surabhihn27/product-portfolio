# Conviction: an AI analyst for consumer investing

**Try it live (real web search, needs a Claude sign-in):** https://claude.ai/artifact/2Q5eiAJPC4NBZPixothNuU

**Saved-run demo (works for anyone):** https://surabhihn27.github.io/product-portfolio/projects/conviction/

Give it a consumer theme. It searches the web for young Indian startups that fit, scores each on six consumer questions with a one-line reason per score, lets you re-weight the rubric to your own thesis, runs first-pass diligence on the company you pick, and drafts a one-page investment memo and a cold email to the founder, with sources.

The live version runs Claude with web search inside a Claude artifact. This GitHub version shows a saved run researched on 23 Dec 2026 from public reporting (12 companies, a full diligence on one, and the memo and email it produced).

## Why I built it
Most of an early-stage investor's week is reading: funding news, product pages, founder backgrounds. That's the part worth automating. The judgment (is this founder special, would I use this every day) is the part worth keeping human. So the tool does the reading and makes its reasoning visible, and the person makes the call.

## The key choices
- **Consumer questions, not generic ones.** Who pays and why; what brings people back; does AI make it 10x better or is it a wrapper; how it spreads; what stops a copy; why this founder.
- **Every score has a reason and a source.** A number you can't argue with is useless in a partner meeting.
- **Your weights, not mine.** Sliders re-rank the list instantly, so a thesis disagreement becomes visible in seconds.
- **Portfolio awareness.** It flags companies the fund already backs and can hide them.
- **Honest uncertainty.** When coverage is thin it says "not disclosed" rather than filling the gap.

## Trade-offs I made
- **One web-searched pass instead of a multi-agent pipeline.** About a minute per theme. It misses companies nobody has written about yet, which is why every memo's next steps say: use the product, talk to customers.
- **Model scores are a first pass.** They are good for triage and bad for decisions; the UI says so on every live run.
- **A saved run alongside live mode,** so it still works for someone without access to the model, and so I could check the output by hand.

## What I'd build next
A weekly watchlist that re-runs saved themes and flags new rounds, hiring spikes and app-rank jumps; and a portfolio mode that re-underwrites a company before its follow-on round.

Files: `index.html` (app), `data.js` (saved run). Not investment advice; scores in the saved run are my own judgment.
