"""Debug of screen.py's replay (development only): for one end day, show the sports positions bought within 24 h of
their end that lost, with the market's dates and its 1-minute midpoint history around the tick and the end date.
Question: are these ticks before the game, as E2 intends, or inside a game whose gamma endDate is not its start?"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-19-endgame-history"
spec = importlib.util.spec_from_file_location("screen", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def main(day: str) -> None:
    ms = {m["id"]: m for m in c.read_jsonl(S.CACHE / f"list-{day}.jsonl")}
    hs = {r["id"]: r for r in c.read_jsonl(S.CACHE / f"hist-{day}.jsonl")}
    rows = []
    for mid, h in hs.items():
        m = ms[mid]
        for tt, p0, age in h["ticks"]:
            if p0 is None or age is None or age > h.get("fid", 10) * 60 + 120:
                continue
            fav, mp = (0, p0) if p0 >= 0.5 else (1, 1 - p0)
            if 0.89 <= mp <= 0.97:
                rows.append((tt, m, fav, mp, age))
                break
    sp = [r for r in rows if S.kind(r[1]) == "sports"]
    hrs = lambda r: (c.parse(r[1]["endDate"]).timestamp() - r[0]) / 3600
    lost = [r for r in sp if hrs(r) <= 24 and S.payout(r[1], r[2]) == 0.0]
    print(f"{day}: first in-band ticks {len(rows)}, sports {len(sp)}, sports within 24 h that lost {len(lost)}")
    print("sports slug prefixes within 24 h:", Counter("-".join(r[1]["slug"].split("-")[:2]) for r in sp if hrs(r) <= 24).most_common(10))
    for tt, m, fav, mp, age in lost[:6]:
        end = c.parse(m["endDate"])
        print(f"\n- {m['slug']} | outcomes {m['outcomes']} final {m['outcomePrices']} fav {fav} mid {mp:.3f} at {c.iso(tt)}"
              f" ({(end.timestamp() - tt) / 3600:.1f} h before end {m['endDate']}); start {m.get('startDate')} closed "
              f"{m.get('closedTime')} vol {float(m.get('volumeNum') or 0):,.0f}")
        tok = json.loads(m["clobTokenIds"])[0] if isinstance(m["clobTokenIds"], str) else m["clobTokenIds"][0]
        h = c.get(f"{S.CLOB}/prices-history", market=tok, startTs=tt - 6 * 3600, endTs=int(end.timestamp()) + 6 * 3600,
                  fidelity=30).get("history", [])
        print("   token-0 midpoint every 30 min from T-6h to end+6h:",
              " ".join(f"{c.iso(x['t'])[5:16]}={x['p']:.3f}" for x in h))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-10-16")
