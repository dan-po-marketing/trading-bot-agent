"""Notes probe (director, 2026-12-18): the shape of Data API v2 /prices-history with `as_of`, the route that replaced the
CLOB's (410 Gone since 2026-12-11, docs.polymarket.com/changelog/predictions). Coverage only: for three window rows of
screens/2026-12-07-llm-price-drift it prints the keys, the number of points, the timestamp type and how far the
returned timestamp lies before as_of and after t0, in seconds. It prints no price."""
from __future__ import annotations

import sys

from lab import common as c

sys.path.insert(0, str(c.ROOT / "screens" / "2026-12-07-llm-price-drift"))
import measure as m  # noqa: E402

V2 = "https://data-api.polymarket.com/v2/prices-history"
c.set_rate("data-api.polymarket.com", 9.0)
rows, _ = m.rows_now()
order, done = m.window(rows)
win = [r for r in rows if r["event"] in set(order)]
for r in (win[0], win[len(win) // 2], win[-1]):
    for k in (1, 3, 7):
        at = r["t0"] + k * m.DAY
        try:
            js = c.get(V2, token_id=r["token"], as_of=at)
            d = js.get("data") or []
            last = d[-1] if d else {}
            ts = last.get("timestamp")
            tsv = c.parse(ts).timestamp() if isinstance(ts, str) else ts
            print(r["market"], k, "keys", sorted(js), "n", len(d), "pointkeys", sorted(last), "tstype", type(ts).__name__,
                  "before_asof_s", (at - tsv) if tsv is not None else None,
                  "after_t0_s", (tsv - r["t0"]) if tsv is not None else None)
        except Exception as e:  # noqa: BLE001
            print(r["market"], k, "error", repr(e)[:300])
