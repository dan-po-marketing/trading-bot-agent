# E3 amendments

## 2026-11-22 02:45 UTC (director), before any forward data
Registration was at 02:40:46 UTC. Rule 1 processes the first decision hour, 03:00 UTC, no earlier than 03:15 UTC, so no
forward hour had been processed when this was written.

**What it says:** the quote at decision hour t (Data, "Quote at hour t"; Rules 2) comes only from candles ending in
[max(`open_time`, E − 30 h), t]. If a market has no candle in that span, it is skipped at t, as Rule 2 already says
for a market with no candle.

**Why:**
- 30 h is `data_from_hours` in the frozen `params.json`. The development screen (`screen.py`) and `exp.py` both work
  this way.
- The protocol's text, "the last 1-minute candle ending at or before t", names no lower bound, so the code and the
  text differed on one point.

**Effect:** the amendment can only remove buys made on a quote older than E − 30 h, never add one. It changes no bar,
cost or parameter.
