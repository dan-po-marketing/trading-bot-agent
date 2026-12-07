"""Screen S = 39 (2026-12-07), news shocks: the event list and the model arm's input. Reads no price, trade or outcome:
only GDELT headlines (title, outlet, 15-minute batch time) extracted by
`screens/2026-12-07-notes-news-shock-source/scan.py` into logs/news-shock/gkg/ (git-ignored).

    --run screens 2026-12-07-news-shock/probe_events.py counts   # how many events each threshold pair gives (counts only)
    --run screens 2026-12-07-news-shock/probe_events.py build    # work/events.json: rules 1-6 of PROTOCOL.md

`screen.py check` calls build_events() again and refuses to go on unless it equals the frozen events.json.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-news-shock"
GKG = c.ROOT / "logs" / "news-shock" / "gkg"
P = json.loads((HERE / "params.json").read_text())
UTC = timezone.utc
Q = timedelta(minutes=15)

TERMS = {
    "crypto": re.compile(r"\b(bitcoins?|btc|ethereum|ether|eth|crypto\w*|stablecoins?|tether|binance|coinbase|defi)\b",
                         re.I),
    "market": re.compile(r"\b(stocks|stock markets?|wall street|s&p 500|s&p|nasdaq|dow jones|dow|equities)\b", re.I),
}
CATS = {
    "security": re.compile(r"\b(hack\w*|exploit\w*|breach\w*|stolen|thefts?|drain\w*|heists?|attacks?|attacked|"
                           r"vulnerabilit\w*|quantum|compromised|outages?|halt\w*|suspend\w*|freez\w*|frozen|"
                           r"insolven\w*|bankrupt\w*|collaps\w*|depeg\w*|fraud\w*|scams?)\b", re.I),
    "regulation": re.compile(r"\b(sec|cftc|regulat\w*|bans?|banned|banning|lawsuits?|sues|sued|suing|charges|charged|"
                             r"indict\w*|arrest\w*|approv\w*|reject\w*|etfs?|bills?|laws?|legislat\w*|senate|"
                             r"congress|executive orders?|treasury|sanction\w*|crackdowns?|licen[cs]\w*|courts?|"
                             r"judges?|rulings?|tax\w*|irs|doj|justice department|white house)\b", re.I),
    "macro": re.compile(r"\b(fed|federal reserve|powell|fomc|rate cuts?|rate hikes?|interest rates?|inflation|cpi|"
                        r"jobs report|payrolls?|unemployment|gdp|recession|tariffs?|trade wars?|wars?|missiles?|"
                        r"invasion|nuclear|shutdown|default|debt ceiling|stimulus)\b", re.I),
}


def ts(x: str) -> datetime:
    return datetime.strptime(x, "%Y%m%d%H%M%S").replace(tzinfo=UTC)


def stamp(d: datetime) -> str:
    return d.strftime("%Y%m%d%H%M%S")


def load() -> tuple[list[datetime], set[datetime], dict[str, dict[datetime, list[dict]]]]:
    """Every batch of the scan range, the batches GDELT answered, and per universe the qualifying articles by batch."""
    d0 = datetime.strptime(P["scan_first_day"], "%Y-%m-%d").replace(tzinfo=UTC)
    d1 = datetime.strptime(P["scan_last_day"], "%Y-%m-%d").replace(tzinfo=UTC)
    batches, ok = [], set()
    arts: dict[str, dict[datetime, list[dict]]] = {u: defaultdict(list) for u in TERMS}
    seen = set()
    d = d0
    while d <= d1:
        st = GKG / f"{d:%Y%m%d}.status.json"
        if not st.exists():
            raise SystemExit(f"scan incomplete: {st.name} missing")
        for k, v in json.loads(st.read_text()).items():
            if v["status"] == "ok":
                ok.add(ts(k))
        with gzip.open(GKG / f"{d:%Y%m%d}.jsonl.gz", "rt") as g:
            for line in g:
                a = json.loads(line)
                key = (a["dom"], a["url"])
                if key in seen:
                    continue
                seen.add(key)
                cats = [k for k, rx in CATS.items() if rx.search(a["title"])]
                if not cats:
                    continue
                for u, rx in TERMS.items():
                    if rx.search(a["title"]):
                        arts[u][ts(a["b"])].append({"b": a["b"], "dom": a["dom"], "title": a["title"], "cats": cats})
        for k in range(96):
            batches.append(d + k * Q)
        d += timedelta(days=1)
    return batches, ok, arts


def reach(batches: list[datetime], ok: set[datetime], by_b: dict[datetime, list[dict]]) -> dict[datetime, int | None]:
    """N(b): distinct outlets with a qualifying title in the trailing hour (batches b-45 .. b); None if one is missing."""
    w = P["window_batches"]
    out = {}
    for b in batches:
        win = [b - k * Q for k in range(w)]
        out[b] = None if any(x not in ok for x in win) else len({a["dom"] for x in win for a in by_b.get(x, [])})
    return out


def baseline(n: dict[datetime, int | None], b: datetime) -> float | None:
    """B(b): the median of N at the same time of day on each of the 14 previous days (at least 10 present)."""
    xs = [n.get(b - timedelta(days=k)) for k in range(1, P["baseline_days"] + 1)]
    xs = [x for x in xs if x is not None]
    return float(median(xs)) if len(xs) >= P["baseline_min_days"] else None


def triggers(batches, n, k_min: int, ratio: float) -> list[tuple[datetime, int, float]]:
    """Rules 3-4: the burst condition, one event per burst episode, at least 25 hours apart."""
    first_d = c.parse(P["period_first_D"])
    last_d = c.parse(P["period_last_D"])
    lag = timedelta(minutes=P["decision_after_min"])
    gap = timedelta(hours=P["refractory_hours"])
    out, prev, reset = [], None, True
    for b in batches:
        x = n.get(b)
        base = baseline(n, b) if x is not None else None
        hit = x is not None and base is not None and x >= k_min and x >= ratio * max(base, 1.0)
        if not hit:
            reset = True
            continue
        if not (first_d <= b + lag <= last_d):
            continue
        if prev is not None and (b - prev < gap or not reset):
            continue
        out.append((b, x, base))
        prev, reset = b, False
    return out


def build_events() -> list[dict]:
    batches, ok, arts = load()
    lag = timedelta(minutes=P["decision_after_min"])
    events = []
    for u in TERMS:
        n = reach(batches, ok, arts[u])
        for b, x, base in triggers(batches, n, P["k_min"][u], P["ratio"][u]):
            dec = b + lag
            win = [b - k * Q for k in range(P["window_batches"])]
            cat = Counter(cc for w in win for a in arts[u].get(w, []) for cc in a["cats"])
            # headlines the judge reads: batches in (b - 60 min, D - 15 min], deduplicated, in time order
            lo, hi = b - P["window_batches"] * Q, dec - Q
            heads, seen_t = [], set()
            x0 = lo + Q
            while x0 <= hi:
                for a in sorted(arts[u].get(x0, []), key=lambda r: (r["dom"], r["title"])):
                    key = re.sub(r"\W+", " ", a["title"].lower()).strip()
                    if key in seen_t:
                        continue
                    seen_t.add(key)
                    heads.append({"b": a["b"], "dom": a["dom"], "title": a["title"]})
                x0 += Q
            cap = P["headlines_cap"]
            if len(heads) > cap:
                heads = heads[:cap // 2] + heads[-(cap - cap // 2):]
            events.append({"id": f"{u[0].upper()}-{b:%Y%m%d%H%M}", "universe": u, "burst_batch": stamp(b),
                           "decision": c.iso(dec), "reach": x, "baseline": base,
                           "cats": dict(sorted(cat.items())), "n_headlines": len(seen_t), "headlines": heads})
    events.sort(key=lambda e: (e["decision"], e["id"]))
    return events


def counts() -> None:
    batches, ok, arts = load()
    print(f"batches {len(batches)}, answered {len(ok)}")
    for u in TERMS:
        n = reach(batches, ok, arts[u])
        vals = sorted(v for v in n.values() if v is not None)
        q = lambda p: vals[int(p * (len(vals) - 1))]
        print(f"{u}: hourly outlets median {q(0.5)}, p90 {q(0.9)}, p99 {q(0.99)}, max {vals[-1]}")
        for k_min in P["count_grid_k"]:
            row = []
            for ratio in P["count_grid_ratio"]:
                row.append(f"R{ratio}:{len(triggers(batches, n, k_min, ratio)):3d}")
            print(f"  K {k_min:3d}  " + "  ".join(row), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "counts":
        counts()
    elif sys.argv[1] == "build":
        ev = build_events()
        c.write_json(HERE / "work" / "events.json", ev)
        by = Counter(e["universe"] for e in ev)
        print(f"{len(ev)} events: {dict(by)}; headlines per event median "
              f"{sorted(len(e['headlines']) for e in ev)[len(ev) // 2] if ev else 0}")
