---
name: paper-autopilot-running
description: "Current Trading Bot setup: the autonomous paper lab (since 2026-11-18) in GitHub Actions, where its state and knowledge live, what changed on 2026-12-01, and what is retired"
metadata:
  node_type: memory
  type: project
  originSessionId: 86c2c7fd-4878-4554-8691-b5badedb1d29
  modified: 2026-12-02T00:10:26.584Z
---

- **The lab (2026-11-18).** Daniel asked for a clean slate:
  - his words: «процесс засетаплен, up and running полностью автономно», "3-5 experiments in parallel, added one at a time", "change the paradigm, not just tune locally";
  - the lab lives in `agent/` (a clone of the private repo dan-po-marketing/trading-bot-agent).
- **Where the live state is written down.** The workspace `AGENTS.md` (section "Active") is kept current; read it first, then `cd agent && git pull && .venv/bin/python -I lab/tick.py --status` and the newest file in `agent/reports/`.
- **How it runs.** `lab/tick.py` on every GitHub run (workflow "lab", file `agent.yml`) at zero tokens; an Opus observer and an Opus director wake only when due. GitHub starts only 3-5 runs a day.
- **2026-12-01 changes** (after the review `research/review-2026-12-01.md`; Daniel made Claude the lead, see [[lead-of-trading-bot]]): stages of 21-180 days, frozen screens with a harness verdict, paper fills at recorded quotes, a 24/7 order-book recorder on Cloudflare (`agent/cloud/bookrec/`), a dated answer on 2027-07-01, no spend ceiling ([[no-spend-restrictions-track-limits]]).
- **v1** (the operator/observer agent, VERDICT NO on 11-05) is archived in `archive/v1/`, tag `v1-final`.
- **Widget.** Paused; rebuilding it for the lab is an open follow-up.

**Why:** Daniel wants Claude to run the whole research process by itself: decide where to look by probabilities, test honestly, report to his phone. See [[no-asks-assume-mobile]].

**How to apply:**
- Never loosen a frozen protocol or a pass condition, and never trade real money: Walt is Daniel's real-money wallet MCP.
- **GitHub runners** can't reach Binance futures (451) or Bybit; use OKX, Hyperliquid, Gate, Deribit, binance.vision archives, or the Mac fetcher.
- Redeploying the recorder needs Daniel's `npx wrangler login` (it expires within days); the running Worker needs none.
