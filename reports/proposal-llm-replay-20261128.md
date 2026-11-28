# Proposal: an LLM-enabled replay, to test family D (not built; for an interactive session)

**Status.** A plan only. The director cannot build it: it needs either a workflow file in `.github/workflows/` or a
change to `lab/tick.py`, and no role may touch either. It asks nothing of Daniel; it is for his next interactive
session (the Orchestrator), which can add the file and dispatch it.

## Why
- **D is the one family with published evidence for the model's edge.** TimeSeek (arXiv 2604.04220, 150 Kalshi
  markets) found LLMs beat the price early in a market's life and lose near the close. The lab tested only the late
  segment (strategies 11-13, family C).
- **A forward stage cannot test it.** At a per-dollar sd of about 1 on mid-priced bets, +5% a dollar needs about
  3,200 resolved independent forecasts at 80% power. A ≤ 42-day stage resolves a few hundred to about 1,000 questions
  opened early enough (map log 2026-11-25).
- **A replay can.** Questions opened after the model's cutoff (June 2026) and resolved by now can be forecast at
  their early decision times with news fed point in time. A no-tool Opus call on 40 headlines cost about $0.024
  (strategy 22).
- **It blocks the end test.** The charter's "Models" condition needs every model-edge family tested by two frontier
  models under a frozen protocol with power. D has never been tested.
- **Nothing else is open.** On 2026-11-28 every family on the map was closed, parked or blocked (map log).

## What to build (either option)
1. **A workflow** `.github/workflows/screen-llm.yml`, shaped like `screen.yml`, with `workflow_dispatch` inputs
   `folder` (a `screens/` folder) and `script` (a file in it). It checks out `main`, installs the venv and the Claude
   Code CLI, gives `CLAUDE_CODE_OAUTH_TOKEN` only to the step that runs the script, and commits only that folder and
   `lab/state/usage.jsonl`.
2. **Or a flag** in `lab/tick.py`: `--run screens <script> --needs-llm` keeps the token for that script, as
   `--test E<n> --needs-llm` already does for an experiment's code.

Either way the screen script:
- calls the model only through `lab/common.py` `llm()`, so every call is logged against the weekly ceiling;
- is idempotent (one JSONL row per forecast; done ids are skipped), so a second dispatch continues the first;
- stops itself at a spend cap fixed in its protocol (for example $45 a dispatch), so the screens' 30% cap holds.

## The D replay (a sketch; its protocol is written and committed before any forecast or outcome is read)
- **Questions:** Polymarket markets outside sports, crypto prices and weather, created 2026-07-01..10-15 and resolved
  by 11-25, at most a few per event. Volume is measured from the tape before the decision, never from final volume
  (LEARNINGS, method rule 12).
- **Decision time:** early in each market's life, for example 48 hours after creation or at 10% of its scheduled
  life.
- **What the model sees:** the question, its rules, and GDELT headlines (raw GKG files, keyless) about its subject
  stamped before the decision time. No prices and no tools, so it cannot read the market's odds.
- **Price:** the real ask at the decision time, taken from the Data API v2 taker tape (strategy 28's method), plus
  the market's taker fee.
- **Rule:** buy the side whose model probability exceeds its ask by ≥ 10¢; $10 a bet; held to the result.
- **Control:** the same questions bet on the side the model did not pick, and the unselected baseline.
- **Second model:** the same frozen prompts through another frontier model (Daniel's Cursor route, as in
  strategy 24).
- **Power and cost:** 1,500 bets see about +7% a dollar at 80% power; 3,200 see +5%. At about $0.03 a forecast,
  3,200 forecasts cost about $100, about 22% of a weekly limit, so the run spans two weeks under the screens' cap.
- **What a result means:**
  - A clean no from two models closes D on the end test.
  - An edge of about 10% a dollar or more would justify a forward stage, which has power at that size.
