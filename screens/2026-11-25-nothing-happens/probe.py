"""Probe for screen S = 15 (family E, "nothing happens"). Field meanings and supply only: no outcome, price or
resolution is read or printed. Markets whose scheduled end is 2026-06-08..06-15, before any window this screen can use.

    --run screens 2026-11-25-nothing-happens/probe.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
A = datetime(2026, 6, 8, tzinfo=timezone.utc)
B = datetime(2026, 6, 15, tzinfo=timezone.utc)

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
    print("events listed", len(rows))
    ev = {str(e["id"]): e for e in rows}
    print("unique events", len(ev))
    tags, kinds, life, vol_bins, fees, shown = Counter(), Counter(), Counter(), Counter(), Counter(), 0
    keys_m, keys_e = Counter(), Counter()
    per_day = Counter()
    for e in ev.values():
        tg = [t.get("slug") for t in (e.get("tags") or []) if isinstance(t, dict)]
        keys_e.update(e.keys())
        for m in e.get("markets") or []:
            keys_m.update(m.keys())
            q = m.get("question") or ""
            outs = jl(m.get("outcomes")) or []
            if outs != ["Yes", "No"]:
                kinds["not yes/no"] += 1
                continue
            if "up or down" in q.lower():
                kinds["up/down"] += 1
                continue
            if "sports" in tg:
                kinds["sports tag"] += 1
                continue
            dl = bool(DEADLINE.search(q))
            ip = bool(IN_PERIOD.search(q))
            k = "deadline" if dl else ("in-period" if ip else "other")
            kinds[k] += 1
            if k == "other":
                continue
            v = float(m.get("volumeNum") or m.get("volume") or 0)
            vol_bins["<1k" if v < 1e3 else "1k-10k" if v < 1e4 else "10k-100k" if v < 1e5 else ">=100k"] += 1
            st = m.get("startDate") or m.get("createdAt")
            en = m.get("endDate")
            try:
                days = (c.parse(en) - c.parse(st)).total_seconds() / 86400
                life["<=7d" if days <= 7 else "7-30d" if days <= 30 else "30-90d" if days <= 90 else ">90d"] += 1
            except Exception:  # noqa: BLE001
                life["?"] += 1
            fs = jl(m.get("feeSchedule"))
            fees[json.dumps(fs, sort_keys=True)[:80] if fs else str(m.get("feesEnabled"))] += 1
            tags.update(tg)
            per_day[(en or "")[:10]] += 1
            if shown < 40 and v >= 1e3:
                shown += 1
                print(f"  [{k}] {q[:110]} | life {days:.0f}d | end {en} | closedTime {m.get('closedTime')} | "
                      f"negRisk {m.get('negRisk')} | tags {tg[:6]}")
    print("kinds", dict(kinds))
    print("volume bins (deadline + in-period)", dict(vol_bins))
    print("life", dict(life))
    print("per end day", dict(sorted(per_day.items())))
    print("fees", fees.most_common(8))
    print("top tags", tags.most_common(40))
    print("market keys", sorted(keys_m))
    print("event keys", sorted(keys_e))


if __name__ == "__main__":
    main()
