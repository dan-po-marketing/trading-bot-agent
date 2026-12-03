"""Map review 2026-12-03, family D: event-level supply of new Polymarket questions (shape only).

For open markets started in the last HOURS hours, classed "question" as in d_supply.py, grouped by event:
- markets an event holds, its earliest start, its markets' scheduled lives;
- per market, the CLOB book of the YES token: best bid, best ask, spread, dollars at the best ask;
- per event, the markets whose spread is at most 6¢ and 10¢ and whose life is 14-150 days;
- 40 sample event titles, to check what the "question" class holds.
It reads no outcome, no trade and no resolved price, and replays no rule.
Output: work/d_events.json. Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-map-review/d_events.py
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-notes-map-review"
HOURS = 72
d_supply = {}
exec((HERE / "d_supply.py").read_text().split("def main()")[0], d_supply)   # reuse klass, list_window, book, pt


def main() -> None:
    end = c.now().replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=HOURS)
    slices, t = [], start
    while t < end:
        slices.append((t, t + timedelta(hours=3)))
        t += timedelta(hours=3)
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for part in ex.map(lambda s: d_supply["list_window"](s[0], s[1], "false"), slices):
            rows += part
    pt, klass = d_supply["pt"], d_supply["klass"]
    seen, qs = set(), []
    for m in rows:
        if m.get("id") in seen or klass(m) != "question" or not m.get("active") or m.get("closed"):
            continue
        seen.add(m.get("id"))
        try:
            outs = json.loads(m.get("outcomes") or "[]")
            toks = json.loads(m.get("clobTokenIds") or "[]")
        except json.JSONDecodeError:
            continue
        if outs != ["Yes", "No"] or len(toks) != 2:
            continue
        s, e = pt(m.get("startDate") or m.get("createdAt")), pt(m.get("endDate"))
        if not s or not e:
            continue
        ev = (m.get("events") or [{}])[0] or {}
        qs.append({"id": m["id"], "ev": ev.get("id"), "title": ev.get("title") or m.get("question"), "tok": toks[0],
                   "start": s, "life": (e - s).total_seconds() / 86400, "neg": bool(m.get("negRisk")),
                   "fee": (m.get("feeSchedule") or {}).get("rate")})
    with ThreadPoolExecutor(8) as ex:
        books = list(ex.map(lambda q: d_supply["book"](q["tok"]), qs))
    evs = defaultdict(list)
    for q, bk in zip(qs, books):
        if bk and bk[0] and bk[1]:
            q["spread"] = round(bk[1][0][0] - bk[0][0][0], 4)
            q["ask_usd"] = round(bk[1][0][0] * bk[1][0][1], 2)
            q["mid"] = round((bk[1][0][0] + bk[0][0][0]) / 2, 4)
        evs[q["ev"]].append(q)
    days = HOURS / 24
    summary = {"window": [c.iso(start), c.iso(end)], "yes_no_question_markets": len(qs), "events": len(evs)}
    for lo, hi in ((14, 150), (14, 60), (30, 150)):
        for sp in (0.03, 0.06, 0.10):
            ok_ev = [k for k, ms in evs.items()
                     if any(lo <= q["life"] <= hi and q.get("spread") is not None and q["spread"] <= sp
                            and 0.05 <= q["mid"] <= 0.95 for q in ms)]
            summary[f"events_per_day_life_{lo}_{hi}_spread_le_{int(sp * 100)}c"] = round(len(ok_ev) / days, 1)
    sizes = sorted(len(v) for v in evs.values())
    summary["markets_per_event"] = {"p50": sizes[len(sizes) // 2], "p90": sizes[int(0.9 * len(sizes))],
                                    "max": sizes[-1]} if sizes else None
    summary["neg_risk_events"] = sum(1 for v in evs.values() if any(q["neg"] for q in v))
    random.seed(7)
    sample = random.sample(sorted(evs), min(40, len(evs)))
    summary["sample_titles"] = [f"{evs[k][0]['title'][:90]} | n={len(evs[k])} | life={evs[k][0]['life']:.0f}d"
                                for k in sample]
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "d_events.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
