"""Coverage probe (before any freeze): which game-total series qualify (listing fields only).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-totals-under/probe_pick.py

From work/probe_series.json.gz: series whose title is a whole-game total (not a team, half, quarter, period, inning
or series total), whose markets' YES sub-titles start with "Over", and with at least 20 settled events on the live
route closing 2026-10-25..2026-12-19 12:00 UTC with an occurrence time. Prints counts per series, the dates covered,
and the close-minus-occurrence spread. No price, quote, volume or result is in the file or read here."""
from __future__ import annotations

import gzip
import json
import statistics as st
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-totals-under"
BAD = ("team", "half", "quarter", "period", "inning", "series", "1h", "2h", "1st", "2nd", "3rd", "4th", "maps",
       "field goal", "corner", "card", "set ")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def main() -> None:
    d = json.loads(gzip.decompress((HERE / "work" / "probe_series.json.gz").read_bytes()))
    rows, info = d["rows"], d["info"]
    lo, hi = ts("2026-10-25T00:00:00Z"), ts("2026-12-19T12:00:00Z")
    keep, dates_all, n_ev, n_mk, med = [], set(), 0, 0, {}
    for tk, ms in sorted(rows.items()):
        title = (info[tk].get("title") or "").lower()
        if any(b in title for b in BAD) or "total" not in (title + tk.lower()):
            continue
        ev = defaultdict(list)
        for m in ms:
            if m["route"] == "live" and m.get("close_time") and lo <= ts(m["close_time"]) < hi:
                ev[m["event_ticker"]].append(m)
        ok = {e: v for e, v in ev.items() if v[0].get("occurrence_datetime")
              and all((m.get("yes_sub_title") or "").startswith("Over") for m in v)}
        if len(ok) < 20:
            continue
        dts = {time_date(ts(v[0]["occurrence_datetime"]) - 14400) for v in ok.values()}
        gaps = [(max(ts(m["close_time"]) for m in v) - ts(v[0]["occurrence_datetime"])) / 3600 for v in ok.values()]
        mk = sum(len(v) for v in ok.values())
        keep.append(tk)
        med[tk] = [round(st.median(gaps), 2), round(st.median(
            [(ts(v[0]["occurrence_datetime"]) - ts(min(m["open_time"] for m in v))) / 3600 for v in ok.values()]), 2)]
        dates_all |= dts
        n_ev += len(ok)
        n_mk += mk
        print(f"{tk:<24} {str(info[tk]['title'])[:36]:<36} {info[tk]['fee_type']} x{info[tk]['fee_multiplier']} "
              f"events {len(ok):>4} (of {len(ev):>4}) markets {mk:>6} dates {len(dts):>3} "
              f"maxclose-occ h med {round(st.median(gaps), 2)} min {round(min(gaps), 2)} max {round(max(gaps), 2)}")
    print("series:", len(keep), "events:", n_ev, "markets:", n_mk, "dates:", len(dates_all),
          min(dates_all) if dates_all else None, max(dates_all) if dates_all else None)
    print(json.dumps(keep))
    print("MEDIANS", json.dumps(med))


def time_date(t: int) -> str:
    import time
    return time.strftime("%Y-%m-%d", time.gmtime(t))


if __name__ == "__main__":
    main()
