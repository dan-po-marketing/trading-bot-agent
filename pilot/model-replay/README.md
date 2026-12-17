# Model-replay pilot data (branch only)

Daniel's go, 2026-12-17. Free public data for one question: does the model, shown only news dated before a
decision hour, forecast Kalshi markets better than their price at that hour?

- `events_in.json`: 451 Kalshi Politics/Elections events from the screen-31 cache (opened from July 2026, planned
  end by 2026-11-28), each with its decision hour T and the markets open at T. No outcomes.
- `collect.py`: keyless GETs. Kalshi wording, rules and bid/ask candles for the 24 h before T; headlines from the
  14 days before T (GDELT DOC, Google News RSS). The news query rule is `terms()`.
- `out/`: written by the workflow `.github/workflows/model-replay-collect.yml` on this branch only.

Nothing here touches main, lab state, secrets or the tick. The analysis lives outside the repo.
