"""Probe (director, 2026-12-18): why every /prices-history fetch failed in the 12-18 readings. Coverage only: it prints
the error text or the NUMBER of history points for one window row at spans of 1, 3, 6 and 7 days. It prints no price,
midpoint, move or outcome."""
from __future__ import annotations

import json
import sys

from lab import common as c

sys.path.insert(0, str(c.ROOT / "screens" / "2026-12-07-llm-price-drift"))
import measure as m  # noqa: E402

rows, _ = m.rows_now()
order, done = m.window(rows)
win = [r for r in rows if r["event"] in set(order)]
for r in (win[0], win[len(win) // 2], win[-1]):
    for days in (1, 3, 6, 7):
        t1 = min(done, r["t0"] + days * m.DAY)
        try:
            js = json.loads(c.get_text(m.CLOB, market=r["token"], startTs=r["t0"], endTs=t1, fidelity=10))
            print(r["market"], days, "points", len(js.get("history", [])), "keys", sorted(js)[:4])
        except Exception as e:  # noqa: BLE001
            print(r["market"], days, "error", repr(e)[:300])
