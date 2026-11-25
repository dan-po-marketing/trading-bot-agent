"""Probe 2 for screen S = 15. Question texts, tags and counts only (no outcome, price or resolution), for markets whose
scheduled end is 2026-06-26..07-03 (a month end, before any window this screen can use).

    --run screens 2026-11-25-nothing-happens/probe2.py
"""
from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
A = datetime(2026, 6, 26, tzinfo=timezone.utc)
B = datetime(2026, 7, 3, tzinfo=timezone.utc)

DEADLINE = re.compile(r"\b(by|before)\s+(the\s+end\s+of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|end|"
                      r"\d{1,2}/|\d{4}|monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|"
                      r"tonight|midnight|q[1-4])", re.I)
IN_PERIOD = re.compile(r"\b(in|during|this)\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|week|month|year|"
                       r"20\d\d|q[1-4])", re.I)


def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def main():
    rows, d = [], A
    while d < B:
        for h in range(0, 24, 6):
            a, b = d + timedelta(hours=h), d + timedelta(hours=h + 6) - timedelta(seconds=1)
            for page in range(21):
                r = c.get(f"{GAMMA}/events", closed="true", limit=100, offset=page * 100,
                          end_date_min=c.iso(a), end_date_max=c.iso(b))
                rows += r
                if len(r) < 100:
                    break
        d += timedelta(days=1)
    ev = {str(e["id"]): e for e in rows}
    print("unique events", len(ev))
    kinds = Counter()
    other_by_tag = defaultdict(list)
    dl_rows, ment = [], 0
    for e in ev.values():
        tg = [t.get("slug") for t in (e.get("tags") or []) if isinstance(t, dict)]
        for m in e.get("markets") or []:
            q = m.get("question") or ""
            if (jl(m.get("outcomes")) or []) != ["Yes", "No"] or "up or down" in q.lower() or "sports" in tg:
                continue
            v = float(m.get("volumeNum") or 0)
            if v < 1000:
                continue
            if "mention-markets" in tg:
                kinds["mention"] += 1
                ment += 1
                continue
            if DEADLINE.search(q):
                kinds["deadline"] += 1
                dl_rows.append((q, m.get("endDate"), m.get("closedTime"), e.get("id"), m.get("negRisk"), tg[:5],
                                round(v)))
                continue
            k = "in-period" if IN_PERIOD.search(q) else "other"
            kinds[k + (" negRisk" if m.get("negRisk") else "")] += 1
            key = tg[0] if tg else "-"
            other_by_tag[(k, key)].append(q)
    print("kinds (volume >= $1k, non-sports yes/no)", dict(kinds))
    print("deadline markets:")
    for r in dl_rows[:60]:
        print("  ", r[0][:100], "| end", r[1], "| closed", r[2], "| ev", r[3], "| negRisk", r[4], "|", r[5], "| vol", r[6])
    random.seed(1)
    print("samples of other / in-period by first tag:")
    for (k, tag), qs in sorted(other_by_tag.items(), key=lambda x: -len(x[1]))[:45]:
        print(f"  [{k}] {tag} ({len(qs)}):", " || ".join(q[:70] for q in random.sample(qs, min(3, len(qs)))))


if __name__ == "__main__":
    main()
