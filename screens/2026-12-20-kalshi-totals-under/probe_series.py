"""Coverage probe (before any freeze): Kalshi's sports game-total series ("over X points/goals/runs").

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-totals-under/probe_series.py

Lists Sports series whose ticker contains TOTAL, and counts settled events and markets per event by route and close
month. It keeps listing fields only: tickers, sub-titles, strike fields, open/close/occurrence/expiration times, fee
type, and one rules text a series. It never reads or stores a price, a quote, a volume, a result or a settlement
value. Output: counts printed, and work/probe_series.json.gz."""
from __future__ import annotations

import gzip
import json
import statistics as st
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-totals-under"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
KEEP = ("ticker", "event_ticker", "yes_sub_title", "no_sub_title", "strike_type", "floor_strike", "cap_strike",
        "custom_strike", "open_time", "close_time", "occurrence_datetime", "expected_expiration_time",
        "settlement_ts", "status")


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


def pages(url, q, key="markets", keep=KEEP, limit_pages=400):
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
    cand = [s for s in series if "TOTAL" in (s.get("ticker") or "")]
    print("TOTAL series:", len(cand))
    for s in cand:
        print("  ", s.get("ticker"), "|", s.get("title"), "|", s.get("frequency"), s.get("fee_type"),
              s.get("fee_multiplier"))
    rows, info = {}, {}
    t0 = time.time()
    for s in cand:
        tk = s["ticker"]
        info[tk] = {"title": s.get("title"), "tags": s.get("tags"), "fee_type": s.get("fee_type"),
                    "fee_multiplier": s.get("fee_multiplier"), "frequency": s.get("frequency")}
        ms = []
        try:
            ms += [dict(m, route="live") for m in pages(f"{K}/markets", {"series_ticker": tk, "status": "settled",
                                                                        "limit": 1000})]
        except Exception as e:  # noqa: BLE001
            info[tk]["live_error"] = str(e)[:120]
        try:
            ms += [dict(m, route="hist") for m in pages(f"{K}/historical/markets", {"series_ticker": tk,
                                                                                   "limit": 1000}, limit_pages=60)]
        except Exception as e:  # noqa: BLE001
            info[tk]["hist_error"] = str(e)[:120]
        rows[tk] = ms
        if ms:
            try:
                one = get_retry(f"{K}/markets/{ms[0]['ticker']}")
                mk = one.get("market", {})
                info[tk]["rules_primary"] = (mk.get("rules_primary") or "")[:500]
            except Exception as e:  # noqa: BLE001
                info[tk]["rules_error"] = str(e)[:120]
        if time.time() - t0 > 1500:
            print("time limit; stopped after", tk)
            break
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_series.json.gz").write_bytes(gzip.compress(json.dumps({"rows": rows, "info": info}).encode()))
    for tk, ms in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        if not ms:
            continue
        ev = defaultdict(list)
        for m in ms:
            ev[m["event_ticker"]].append(m)
        per_ev = [len(v) for v in ev.values()]
        months = Counter()
        live_months = Counter()
        for v in ev.values():
            mo = (v[0]["close_time"] or "")[:7]
            months[mo] += 1
            if v[0]["route"] == "live":
                live_months[mo] += 1
        gaps = [(ts(v[0]["close_time"]) - ts(v[0]["occurrence_datetime"])) / 3600 for v in ev.values()
                if v[0].get("occurrence_datetime") and v[0].get("close_time")]
        opens = [(ts(v[0]["occurrence_datetime"]) - ts(v[0]["open_time"])) / 3600 for v in ev.values()
                 if v[0].get("occurrence_datetime") and v[0].get("open_time")]
        st_types = Counter(m.get("strike_type") for m in ms)
        print(f"{tk:<26} {str(info[tk]['title'])[:40]:<40} fee {info[tk]['fee_type']} x{info[tk]['fee_multiplier']} "
              f"events {len(ev):>5} markets {len(ms):>6} mk/ev med {st.median(per_ev)} "
              f"strike {dict(st_types)} close-occ h med {round(st.median(gaps), 2) if gaps else None} "
              f"occ-open h med {round(st.median(opens), 1) if opens else None} errs "
              f"{info[tk].get('live_error') or ''}{info[tk].get('hist_error') or ''}")
        print("    months", sorted(months.items()))
        print("    live  ", sorted(live_months.items()))
    for tk in [k for k, v in sorted(rows.items(), key=lambda kv: -len(kv[1]))][:8]:
        print(tk, "rules:", info[tk].get("rules_primary"))
        smp = rows[tk][:2]
        print("   sample:", json.dumps(smp)[:700])


if __name__ == "__main__":
    main()
