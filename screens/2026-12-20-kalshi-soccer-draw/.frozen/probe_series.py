"""Coverage probe (before any freeze): Kalshi's soccer game series and their "Tie" markets.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-soccer-draw/probe_series.py

Lists Sports series, keeps the soccer game series (three-way: two teams and a tie), and counts settled events by
route and close month. It keeps listing fields only: tickers, sub-titles, open/close/occurrence/expiration times,
fee type, and one rules text a series. It never reads or stores a price, a quote, a volume, a result or a
settlement value. Output: counts printed, and work/probe_series.json.gz."""
from __future__ import annotations

import gzip
import json
import statistics as st
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-soccer-draw"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
KEEP = ("ticker", "event_ticker", "yes_sub_title", "open_time", "close_time", "occurrence_datetime",
        "expected_expiration_time", "settlement_ts", "status")
SOCCER_WORDS = ("soccer", "football", "premier", "liga", "serie a", "bundesliga", "ligue", "mls", "champions",
                "europa", "eredivisie", "primeira", "uefa", "fifa", "world cup", "copa", "cup", "league", "fc")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def get_retry(url, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception as e:  # noqa: BLE001
            if "404" in str(e) or k == 5:
                raise
            time.sleep(5 * (k + 1))


def pages(url, q, key="markets", keep=KEEP, limit_pages=300):
    out, cur = [], None
    for _ in range(limit_pages):
        qq = dict(q)
        if cur:
            qq["cursor"] = cur
        r = get_retry(url, **qq)
        ms = r.get(key, [])
        out += [{k: m.get(k) for k in keep} for m in ms] if keep else ms
        cur = r.get("cursor")
        if not cur or not ms:
            break
    return out


def main() -> None:
    # Kalshi basic tier: 20 reads a second published; listings drew 429 above about 4 a second (LEARNINGS 11-30).
    c.set_rate(HOST, 3.5)
    print("historical cutoff:", get_retry(f"{K}/historical/cutoff"))
    sr = get_retry(f"{K}/series", category="Sports")
    series = sr.get("series", [])
    print("sports series:", len(series))
    cand = []
    for s in series:
        t = (s.get("ticker") or "")
        title = (s.get("title") or "").lower()
        tags = " ".join(s.get("tags") or []).lower()
        if t.endswith("GAME") and ("soccer" in tags or any(w in title for w in SOCCER_WORDS)):
            cand.append(s)
    print("soccer-like GAME series:", len(cand))
    rows, info = {}, {}
    for s in cand:
        tk = s["ticker"]
        info[tk] = {"title": s.get("title"), "tags": s.get("tags"), "fee_type": s.get("fee_type"),
                    "fee_multiplier": s.get("fee_multiplier"), "frequency": s.get("frequency")}
        ms = []
        try:
            ms += [dict(m, route="hist") for m in pages(f"{K}/historical/markets", {"series_ticker": tk, "limit": 1000})]
        except Exception as e:  # noqa: BLE001
            info[tk]["hist_error"] = str(e)[:120]
        try:
            ms += [dict(m, route="live") for m in pages(f"{K}/markets", {"series_ticker": tk, "status": "settled",
                                                                        "limit": 1000})]
        except Exception as e:  # noqa: BLE001
            info[tk]["live_error"] = str(e)[:120]
        rows[tk] = ms
        if ms:
            try:
                one = get_retry(f"{K}/markets/{ms[-1]['ticker']}")
                mk = one.get("market", {})
                info[tk]["rules_primary"] = (mk.get("rules_primary") or "")[:400]
            except Exception as e:  # noqa: BLE001
                info[tk]["rules_error"] = str(e)[:120]
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_series.json.gz").write_bytes(gzip.compress(json.dumps({"rows": rows, "info": info}).encode()))
    total = Counter()
    for tk, ms in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        ev = defaultdict(list)
        for m in ms:
            ev[m["event_ticker"]].append(m)
        three = [v for v in ev.values() if len(v) == 3 and any((m.get("yes_sub_title") or "").lower() in ("tie", "draw")
                                                               for m in v)]
        months = Counter((v[0]["close_time"] or "")[:7] for v in three)
        gaps = [(ts(v[0]["close_time"]) - ts(v[0]["occurrence_datetime"])) / 3600 for v in three
                if v[0].get("occurrence_datetime") and v[0].get("close_time")]
        opens = [(ts(v[0]["occurrence_datetime"]) - ts(v[0]["open_time"])) / 3600 for v in three
                 if v[0].get("occurrence_datetime") and v[0].get("open_time")]
        exp = [(ts(v[0]["expected_expiration_time"]) - ts(v[0]["occurrence_datetime"])) / 3600 for v in three
               if v[0].get("occurrence_datetime") and v[0].get("expected_expiration_time")]
        routes = Counter(v[0]["route"] for v in three)
        total["events"] += len(ev)
        total["three_way_with_tie"] += len(three)
        print(f"{tk:<22} {str(info[tk]['title'])[:38]:<38} fee {info[tk]['fee_type']} x{info[tk]['fee_multiplier']} "
              f"events {len(ev):>5} 3-way+tie {len(three):>5} routes {dict(routes)} "
              f"close-occ h med {round(st.median(gaps), 2) if gaps else None} "
              f"occ-open h med {round(st.median(opens), 1) if opens else None} "
              f"exp-occ h med {round(st.median(exp), 1) if exp else None}")
        print("    months", sorted(months.items()))
    print("totals:", dict(total))
    for tk in list(info)[:6]:
        print(tk, "rules:", info[tk].get("rules_primary"))
    # one sample of listing fields for the largest series
    big = max(rows, key=lambda k: len(rows[k])) if rows else None
    if big:
        print("sample", json.dumps(rows[big][:3], indent=0)[:1500])


if __name__ == "__main__":
    main()
