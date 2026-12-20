"""Coverage probe (before any freeze): a table from work/probe_series.json.gz (listing fields only).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-soccer-draw/probe_table.py

For each series whose rules text names a soccer game: three-way events with a Tie market, by route and close month,
and the median hours from occurrence to close and from open to occurrence. Reads no price, quote, volume or result."""
from __future__ import annotations

import gzip
import json
import statistics as st
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-soccer-draw"
WORK = HERE / "work"


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def main() -> None:
    d = json.loads(gzip.decompress((WORK / "probe_series.json.gz").read_bytes()))
    rows, info = d["rows"], d["info"]
    soccer = sorted(tk for tk in rows if "soccer" in (info[tk].get("rules_primary") or "").lower()
                    and not tk.startswith("KXESOCCER"))
    other = sorted(tk for tk in rows if tk not in soccer and rows[tk])
    print("non-soccer or no rules text, with markets:", [(tk, len(rows[tk])) for tk in other][:60])
    tot_m, tot_r = Counter(), Counter()
    table = []
    for tk in soccer:
        ev = defaultdict(list)
        for m in rows[tk]:
            ev[m["event_ticker"]].append(m)
        three = [v for v in ev.values() if len(v) == 3 and sum((m.get("yes_sub_title") or "") == "Tie" for m in v) == 1]
        if not three:
            continue
        g = [(ts(v[0]["close_time"]) - ts(v[0]["occurrence_datetime"])) / 3600 for v in three
             if v[0].get("occurrence_datetime") and v[0].get("close_time")]
        o = [(ts(v[0]["occurrence_datetime"]) - ts(v[0]["open_time"])) / 3600 for v in three
             if v[0].get("occurrence_datetime") and v[0].get("open_time")]
        months = Counter((v[0]["close_time"] or "")[:7] for v in three)
        routes = Counter(v[0]["route"] for v in three)
        tot_m.update(months)
        tot_r.update(routes)
        q = sorted(g)
        table.append((len(three), tk, info[tk].get("fee_type"), dict(routes),
                      [round(q[int(len(q) * p)], 2) for p in (0.05, 0.5, 0.95)] if q else None,
                      round(st.median(o), 1) if o else None, min(months), max(months)))
    for row in sorted(table, reverse=True):
        print(row)
    print("soccer series with 3-way events:", len(table), "events:", sum(r[0] for r in table))
    print("by route:", dict(tot_r))
    print("by close month:", sorted(tot_m.items()))
    big = max(table)[1]
    print("sample tickers", big, [m["ticker"] for m in rows[big][:6]])
    (WORK / "soccer_series.json").write_text(json.dumps(sorted(r[1] for r in table)))


if __name__ == "__main__":
    main()
