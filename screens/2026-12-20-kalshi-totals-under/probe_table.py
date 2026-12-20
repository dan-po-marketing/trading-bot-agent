"""Coverage probe (before any freeze): summary of work/probe_series.json.gz (listing fields only).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-totals-under/probe_table.py

Prints the 40 largest game-total series: events, markets an event, events by close month and route, open and close
timing relative to the occurrence time, strike spacing, and the rules text. No price, quote, volume or result is
in the file or read here."""
from __future__ import annotations

import gzip
import json
import statistics as st
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-totals-under"


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def main() -> None:
    d = json.loads(gzip.decompress((HERE / "work" / "probe_series.json.gz").read_bytes()))
    rows, info = d["rows"], d["info"]
    tot = Counter()
    for tk, ms in sorted(rows.items(), key=lambda kv: -len({m["event_ticker"] for m in kv[1]}))[:40]:
        ev = defaultdict(list)
        for m in ms:
            ev[m["event_ticker"]].append(m)
        per_ev = [len(v) for v in ev.values()]
        months, live = Counter(), Counter()
        for v in ev.values():
            mo = (v[0]["close_time"] or "")[:7]
            months[mo] += 1
            if v[0]["route"] == "live":
                live[mo] += 1
        gaps = [(ts(v[0]["close_time"]) - ts(v[0]["occurrence_datetime"])) / 3600 for v in ev.values()
                if v[0].get("occurrence_datetime") and v[0].get("close_time")]
        opens = [(ts(v[0]["occurrence_datetime"]) - ts(v[0]["open_time"])) / 3600 for v in ev.values()
                 if v[0].get("occurrence_datetime") and v[0].get("open_time")]
        noocc = sum(1 for v in ev.values() if not v[0].get("occurrence_datetime"))
        steps = []
        for v in list(ev.values())[:200]:
            ks = sorted(float(m["floor_strike"]) for m in v if m.get("floor_strike") is not None)
            steps += [round(b - a, 2) for a, b in zip(ks, ks[1:])]
        tot["events"] += len(ev)
        tot["live_events"] += sum(live.values())
        q = lambda xs, p: round(sorted(xs)[int(p * (len(xs) - 1))], 2) if xs else None  # noqa: E731
        print(f"{tk:<24} {str(info[tk]['title'])[:34]:<34} ev {len(ev):>5} live {sum(live.values()):>5} "
              f"mk/ev med {st.median(per_ev)} max {max(per_ev)} no_occ {noocc} "
              f"close-occ h p05/50/95 {q(gaps, .05)}/{q(gaps, .5)}/{q(gaps, .95)} "
              f"occ-open h med {q(opens, .5)} step {Counter(steps).most_common(2)} "
              f"sub {Counter(m.get('yes_sub_title') for m in ms).most_common(1)[0][0] if ms else ''}")
        print("    months", sorted(months.items()))
        print("    rules:", (info[tk].get("rules_primary") or "")[:300])
    print("top-40 totals:", dict(tot))


if __name__ == "__main__":
    main()
