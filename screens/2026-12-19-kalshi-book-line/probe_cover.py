"""Coverage probe (before any freeze), counts only.

1. Kalshi: historical cutoff; settled game markets per series with close in the window (listing fields only).
2. ESPN: for a sample of dates, how many games' summaries carry a DraftKings moneyline with open and close entries,
   the FORMAT class of the odds strings (sign + digit count, never the digits), and the gap in seconds between ESPN's
   scheduled start and the first wall-clocked play. No line value, price, score or result is printed or stored.

    --run screens 2026-12-19-kalshi-book-line/probe_cover.py
"""
from __future__ import annotations

import json
import re
import statistics as st
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-19-kalshi-book-line"
K = "https://api.elections.kalshi.com/trade-api/v2"
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
SER = {"KXNCAAMBGAME": ("basketball/mens-college-basketball", "50"),
       "KXNCAAWBGAME": ("basketball/womens-college-basketball", "50"),
       "KXNBAGAME": ("basketball/nba", None), "KXNHLGAME": ("hockey/nhl", None)}
WIN = ("2026-11-03T00:00:00Z", "2026-12-19T00:00:00Z")
SAMPLE_DATES = ["20261115", "20261206"]


def ts(s):
    return int(c.parse(s).timestamp())


def fmt(s) -> str:
    s = str(s or "")
    return re.sub(r"\d", "9", s)[:8] if s else "none"


def main() -> int:
    c.set_rate("api.elections.kalshi.com", 4.0)   # 20 a second published; listing drew 429s above about 4 (LEARNINGS)
    out = {}
    try:
        out["cutoff"] = c.get(f"{K}/historical/cutoff")
    except Exception as e:  # noqa: BLE001
        out["cutoff"] = {"error": type(e).__name__}
    for s in SER:
        n, cur, evs = 0, None, set()
        for _ in range(100):
            q = {"series_ticker": s, "status": "settled", "limit": 1000,
                 "min_close_ts": ts(WIN[0]), "max_close_ts": ts(WIN[1]) - 1}
            if cur:
                q["cursor"] = cur
            try:
                r = c.get(f"{K}/markets", **q)
            except Exception as e:  # noqa: BLE001
                out[f"list_{s}"] = {"error": type(e).__name__}
                break
            ms = r.get("markets") or []
            n += len(ms)
            evs |= {m.get("event_ticker") for m in ms}
            cur = r.get("cursor")
            if not cur or not ms:
                break
        out[f"list_{s}"] = {"markets": n, "events": len(evs)}
        print(s, n, len(evs))
    for s, (path, grp) in SER.items():
        for d in SAMPLE_DATES:
            q = {"dates": d, "limit": 300}
            if grp:
                q["groups"] = grp
            try:
                evs = c.get(f"{ESPN}/{path}/scoreboard", **q).get("events") or []
            except Exception as e:  # noqa: BLE001
                out[f"espn_{s}_{d}"] = {"error": type(e).__name__}
                continue
            evs = evs[:40]
            cnt, fm, gaps = Counter(), Counter(), []
            for e in evs:
                try:
                    sm = c.get(f"{ESPN}/{path}/summary", event=e.get("id"))
                except Exception:  # noqa: BLE001
                    cnt["summary_failed"] += 1
                    continue
                cnt["summaries"] += 1
                pc = [x for x in (sm.get("pickcenter") or [])]
                if pc:
                    cnt["with_pickcenter"] += 1
                dk = [x for x in pc if ((x.get("provider") or {}).get("name") or "") == "DraftKings"]
                if dk:
                    ml = dk[0].get("moneyline") or {}
                    h, a = (ml.get("home") or {}), (ml.get("away") or {})
                    if (h.get("close") or {}).get("odds") and (a.get("close") or {}).get("odds"):
                        cnt["dk_close_both"] += 1
                    if (h.get("open") or {}).get("odds") and (a.get("open") or {}).get("odds"):
                        cnt["dk_open_both"] += 1
                    fm[fmt((h.get("close") or {}).get("odds"))] += 1
                provs = {((x.get("provider") or {}).get("name") or "?") for x in pc}
                for p in provs:
                    cnt[f"prov_{p}"] += 1
                plays = sm.get("plays") or []
                wc = [p.get("wallclock") for p in plays if p.get("wallclock")]
                if wc and e.get("date"):
                    gaps.append(ts(wc[0]) - ts(e["date"]))
                    cnt["with_wallclock"] += 1
            out[f"espn_{s}_{d}"] = {"games_listed_sampled": len(evs), **cnt, "close_format": dict(fm),
                                    "first_play_minus_sched_s": (
                                        {"median": st.median(gaps), "min": min(gaps), "max": max(gaps)}
                                        if gaps else None)}
            print(s, d, dict(cnt))
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe_cover.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
