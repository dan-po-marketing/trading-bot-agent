"""Screen S = 39 (2026-12-07), news shocks: the model arm's judging, one event at a time, in decision-time order.
Reads no price, trade or outcome: only work/events.json (headlines up to each decision time; probe_events.py).

    --run screens 2026-12-07-news-shock/probe_judge.py next
    --run screens 2026-12-07-news-shock/probe_judge.py set <event id> <long|short|none> <size 0.5|1> <known yes|no> <reason>
    --run screens 2026-12-07-news-shock/probe_judge.py export   # work/judgments.json, once every event is judged
    --run screens 2026-12-07-news-shock/probe_judge.py publish  # byte copies to the folder top: events.json, judgments.json

`next` shows only the earliest event not yet judged. `set` accepts only that event, appends the judgment with the wall
clock time to work/judgments.jsonl, then shows the next event. So no judgment is written after a later event's
headlines were shown (rule 7 of PROTOCOL.md). Every call is logged by the harness in lab/state/screens.jsonl.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-news-shock"
EV = HERE / "work" / "events.json"
JL = HERE / "work" / "judgments.jsonl"
BASKET = {"crypto": "BTC and ETH perpetuals, half each", "market": "S&P 500 (SPY) and Nasdaq-100 (QQQ) perpetuals, half each"}


def state() -> tuple[list[dict], list[dict]]:
    ev = json.loads(EV.read_text())
    js = c.read_jsonl(JL) if JL.exists() else []
    return ev, js


def show(e: dict, k: int, n: int) -> None:
    d = c.parse(e["decision"])
    print(f"EVENT {k + 1} of {n}: {e['id']}")
    print(f"universe: {e['universe']}; trade: {BASKET[e['universe']]}")
    print(f"decision time: {d:%A %Y-%m-%d %H:%M} UTC (the burst: {e['reach']} outlets in the hour to "
          f"{e['burst_batch'][8:10]}:{e['burst_batch'][10:12]} UTC against a usual {e['baseline']:g}; "
          f"categories {e['cats']})")
    print(f"headlines seen by the decision time ({len(e['headlines'])} shown of {e['n_headlines']} distinct):")
    for h in e["headlines"]:
        print(f"  {h['b'][8:10]}:{h['b'][10:12]} {h['dom'][:28]:28s} | {h['title'][:220]}")
    print("Question: from the price at the decision time, over the next 24 hours: long, short or none, size 0.5 or 1;"
          " do you remember this event or what prices did after it (known yes/no)?")


def main() -> None:
    ev, js = state()
    done = {j["id"] for j in js}
    if sys.argv[1] == "set":
        eid, dr, size, known = sys.argv[2:6]
        reason = " ".join(sys.argv[6:])
        nxt = next((e for e in ev if e["id"] not in done), None)
        if nxt is None or eid != nxt["id"]:
            raise SystemExit(f"refused: the next event to judge is {nxt['id'] if nxt else 'none'}, not {eid}")
        if dr not in ("long", "short", "none") or float(size) not in (0.5, 1.0) or known not in ("yes", "no"):
            raise SystemExit("refused: direction long|short|none, size 0.5|1, known yes|no")
        c.append_jsonl(JL, {"id": eid, "dir": dr, "size": float(size) if dr != "none" else 0.0, "known": known,
                            "reason": reason[:300], "judged_at": c.iso(datetime.now().astimezone())})
        done.add(eid)
        print(f"recorded {eid}: {dr} {size} known={known}")
    if sys.argv[1] in ("next", "set"):
        k = next((i for i, e in enumerate(ev) if e["id"] not in done), None)
        if k is None:
            print(f"all {len(ev)} events judged")
            return
        show(ev[k], k, len(ev))
    elif sys.argv[1] == "export":
        if len(done) != len(ev):
            raise SystemExit(f"refused: {len(ev) - len(done)} events not judged")
        order = {e["id"]: i for i, e in enumerate(ev)}
        out = sorted(js, key=lambda j: order[j["id"]])
        c.write_json(HERE / "work" / "judgments.json", out)
        from collections import Counter
        print(f"exported {len(out)}: {dict(Counter(j['dir'] for j in out))}; known yes {sum(j['known'] == 'yes' for j in out)}")
    elif sys.argv[1] == "publish":
        out = json.loads((HERE / "work" / "judgments.json").read_text())
        if [j["id"] for j in out] != [e["id"] for e in ev] or len(done) != len(ev):
            raise SystemExit("refused: work/judgments.json is not one judgment per event, in order; run export")
        for name in ("events.json", "judgments.json"):
            (HERE / name).write_bytes((HERE / "work" / name).read_bytes())
            print(f"{name}: sha256 {c.sha256(HERE / name)}")


if __name__ == "__main__":
    main()
