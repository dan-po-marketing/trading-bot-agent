"""Exploratory, written after screen S = 22 reached its verdict (VOID). Information only: never a gate, never a basis for
registration without a new protocol. Usage: explore.py hist | live

hist: for each matched game's first signal (Kalshi mid 0.85-0.97, Polymarket midpoint >= 2c under Kalshi's bid), what
      did Polymarket's tape show around the decision time T? Trades of the favourite's token in (T, T + 1 h], their prices
      against Kalshi's bid and Polymarket's midpoint at T, and the lowest price a maker sold it at (an ask that existed).
live: right now, for matched open games with a heavy favourite on Kalshi, Polymarket's live best ask and depth against
      Kalshi's live bid: how often could a taker buy on Polymarket below Kalshi's bid?"""
from __future__ import annotations

import bisect
import importlib.util
import json
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

from lab import common as c

spec = importlib.util.spec_from_file_location("scr", str(c.ROOT / "screens" / "2026-11-27-kalshi-signal" / "screen.py"))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
H = 3600


def q(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 4) if xs else None


def hist() -> None:
    matches = S.load_matches()
    hist_, _ = S.load_hist()
    kq, _ = S.load_kq()
    rows = []
    for p in matches:
        st = S.states(p, hist_, kq)
        k = next((i for i, x in enumerate(st) if x and x[5]), None)
        if k is None:
            continue
        j, kb, ka, km, pm, _ = st[k]
        t = S.decision_times(p["g"]["start"])[k]
        f = S.CACHE / "tapes" / f"{p['g']['m']['id']}.json"
        tp = json.loads(f.read_text())["rows"] if f.exists() else []
        after = [r for r in tp if t < r[4] <= t + H]
        before = [r for r in tp if t - H < r[4] <= t]
        # prices of the favourite X implied by each row: a row on X at px, or on the other token at 1 - px
        def xprice(r):
            return r[2] if r[0] == j else (1 - r[2] if r[0] == 1 - j else None)
        px_after = [xprice(r) for r in after if xprice(r) is not None]
        maker_ask_before = [r[2] for r in before if r[0] == j and r[1] == "S"]   # someone sold X at this price
        buys_after = [r[2] for r in after if r[0] == j and r[1] == "B"]
        pay = float(p["g"]["m"]["prices"][j])
        rows.append({"kb": kb, "km": km, "pm": pm, "pay": pay, "n_after": len(after), "px_after": px_after,
                     "min_sell_before": min(maker_ask_before) if maker_ask_before else None,
                     "min_buy_after": min(buys_after) if buys_after else None, "sport": p["sport"]})
    n = len(rows)
    with_trades = [r for r in rows if r["px_after"]]
    print(f"first signals {n}; with any trade of the game in the next hour {len(with_trades)}")
    print("sports:", dict(Counter(r["sport"] for r in rows)))
    print("Kalshi bid - PM mid at the signal: median", q([r["kb"] - r["pm"] for r in rows], 0.5),
          "p90", q([r["kb"] - r["pm"] for r in rows], 0.9))
    vw = [statistics.mean(r["px_after"]) for r in with_trades]
    print("mean traded price of X in the next hour, minus PM mid:", q([v - r["pm"] for v, r in zip(vw, with_trades)], 0.5),
          "minus Kalshi bid:", q([v - r["kb"] for v, r in zip(vw, with_trades)], 0.5))
    mb = [r for r in rows if r["min_buy_after"] is not None]
    print(f"games with a buy row of X in the next hour {len(mb)}; lowest buy minus Kalshi bid: median "
          f"{q([r['min_buy_after'] - r['kb'] for r in mb], 0.5)}, share below Kalshi bid "
          f"{sum(r['min_buy_after'] < r['kb'] for r in mb) / max(len(mb), 1):.2f}")
    ms = [r for r in rows if r["min_sell_before"] is not None]
    print(f"games with a sell row of X in the hour before: {len(ms)}; lowest sale minus Kalshi bid: median "
          f"{q([r['min_sell_before'] - r['kb'] for r in ms], 0.5)}")
    for lab, sub in (("all", rows), ("traded next hour", with_trades), ("no trade next hour",
                                                                        [r for r in rows if not r["px_after"]])):
        if len(sub) > 1:
            print(f"  {lab:20s} n {len(sub):4d} win {sum(r['pay'] for r in sub) / len(sub):.3f} "
                  f"mean PM mid {statistics.mean(r['pm'] for r in sub):.3f} mean Kalshi bid "
                  f"{statistics.mean(r['kb'] for r in sub):.3f}")


def live() -> None:
    now = datetime.now(timezone.utc)
    kms = []
    for s in S.SERIES:
        cur = None
        for _ in range(10):
            qd = {"series_ticker": s, "status": "open", "limit": 1000}
            if cur:
                qd["cursor"] = cur
            r = c.get(f"{S.K}/markets", **qd)
            for m in r.get("markets", []):
                kms.append({"ticker": m["ticker"], "event": m["event_ticker"], "series": s,
                            "code": m["ticker"].rsplit("-", 1)[-1], "name": m.get("yes_sub_title"),
                            "open": S.pt(m.get("open_time")),
                            "occ": S.pt(m.get("occurrence_datetime") or m.get("expected_expiration_time")),
                            "kb": float(m.get("yes_bid_dollars") or 0), "ka": float(m.get("yes_ask_dollars") or 0)})
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    games = {}
    d = now - timedelta(hours=6)
    while d < now + timedelta(days=2):
        for e in S.list_slice("false", d, d + timedelta(hours=6) - timedelta(seconds=1)) or []:
            ce = S.compact_event(e)
            if ce and len(ce["ml"]) == 1 and len(ce["ml"][0]["outcomes"]) == 2 and ce["ml"][0]["start"]:
                m = ce["ml"][0]
                if m["start"] > now.timestamp() + 2 * H:
                    games[ce["gameId"]] = {"gid": ce["gameId"], "sport": ce["sport"], "start": m["start"], "m": m,
                                           "teams": ce["teams"]}
        d += timedelta(hours=6)
    by_sport = {}
    for g in games.values():
        by_sport.setdefault(g["sport"], []).append(g)
    evs = {}
    for m in kms:
        evs.setdefault(m["event"], []).append(m)
    out = Counter()
    gaps = []
    for ev, ms in evs.items():
        if len(ms) != 2 or not ms[0]["occ"]:
            continue
        sp = S.SERIES[ms[0]["series"]]
        cands = []
        for g in by_sport.get(sp, []):
            if ms[0]["occ"] - S.MATCH_BEFORE <= g["start"] <= ms[0]["occ"]:
                cd = S.candidate(ms, g)
                if cd:
                    cands.append((cd[1], g, cd[0]))
        cands.sort(key=lambda x: -x[0])
        if not cands or (len(cands) > 1 and cands[0][0] == cands[1][0]):
            continue
        _, g, mp = cands[0]
        out["matched open games, start > now + 2 h"] += 1
        for m in ms:
            kb, ka = m["kb"], m["ka"]
            if not (0 < kb < ka < 1) or ka - kb > S.K_SPREAD + 1e-9:
                continue
            km = (kb + ka) / 2
            if not (S.BAND[0] <= km <= S.BAND[1]):
                continue
            out["heavy favourite on Kalshi"] += 1
            j = mp[m["ticker"]]
            try:
                b = c.get(f"{S.CLOB}/book", token_id=g["m"]["tokens"][j])
            except Exception:  # noqa: BLE001
                out["book failed"] += 1
                continue
            asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks", []))
            bids = sorted((float(x["price"]), float(x["size"])) for x in b.get("bids", []))
            if not asks:
                out["no ask"] += 1
                continue
            a0 = asks[0][0]
            b0 = bids[-1][0] if bids else None
            dep = sum(p * s for p, s in asks if p <= kb - 0.01 + 1e-9)
            gaps.append({"sport": sp, "ask_minus_kb": round(a0 - kb, 4), "mid_gap": round(kb - ((a0 + b0) / 2), 4)
                         if b0 else None, "spread": round(a0 - b0, 4) if b0 else None, "depth_below": round(dep, 1)})
            if a0 <= kb - 0.01 + 1e-9:
                out["PM ask <= Kalshi bid - 1c"] += 1
            if a0 <= kb + 1e-9:
                out["PM ask <= Kalshi bid"] += 1
    print(json.dumps(dict(out), indent=1))
    if gaps:
        print("PM ask - Kalshi bid: p10", q([x["ask_minus_kb"] for x in gaps], 0.1), "median",
              q([x["ask_minus_kb"] for x in gaps], 0.5), "p90", q([x["ask_minus_kb"] for x in gaps], 0.9))
        print("PM spread median", q([x["spread"] for x in gaps if x["spread"] is not None], 0.5))
        cheap = [x for x in gaps if x["ask_minus_kb"] <= -0.01 + 1e-9]
        print("cheap asks:", cheap[:15])
        print("by sport:", dict(Counter(x["sport"] for x in gaps)), "cheap by sport:",
              dict(Counter(x["sport"] for x in cheap)))


if __name__ == "__main__":
    {"hist": hist, "live": live}[sys.argv[1]]()
