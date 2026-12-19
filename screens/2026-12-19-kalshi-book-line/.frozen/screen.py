"""Screen 48 (2026-12-19): Kalshi game markets against DraftKings' closing moneyline. Rules: PROTOCOL.md (rules 1-15);
numbers: params.json.

    --run screens 2026-12-19-kalshi-book-line/screen.py list      # Kalshi listing + ESPN scoreboards -> matches
    --run screens 2026-12-19-kalshi-book-line/screen.py espn      # ESPN summaries: line, tip, winner (resumable)
    --run screens 2026-12-19-kalshi-book-line/screen.py candles   # Kalshi 1-minute candles before the tip (resumable)
    --run screens 2026-12-19-kalshi-book-line/screen.py sim       # signals, fills, tape sizes, bank, P&L -> results.json

Each download phase stops itself after T_LIMIT_S and exits 0, printing "incomplete"; rerun it until it prints
"complete". `sim` exits 3 while a download is incomplete. Downloads go to work/ compressed, written atomically."""
from __future__ import annotations

import bisect
import difflib
import gzip
import json
import math
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-19-kalshi-book-line"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
P = json.loads((HERE / "params.json").read_text())
SER = P["series"]
T_LIMIT_S = 17 * 60          # each download run stops itself inside tick.py's 20-minute limit
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes
    # drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s.
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))
    # ESPN publishes no rate limit: the lab's default cap (lab/common.py DEFAULT_RATE, 0.4 a second) applies.


def get_retry(url: str, tries: int = 6, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            if k == tries - 1:
                raise
        time.sleep(5 * (k + 1))


def dollars(d: dict | None, key: str = "close") -> float | None:
    """A candle side's close in dollars: live candles carry `close_dollars`, older ones `close` (cents or dollars)."""
    if not d:
        return None
    s = d.get(f"{key}_dollars")
    if s in (None, ""):
        s = d.get(key)
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


def et_day(t: int) -> str:
    """US Eastern calendar date (EST in the whole window, params et_offset_h)."""
    return datetime.fromtimestamp(t + int(P["et_offset_h"]) * 3600, timezone.utc).strftime("%Y-%m-%d")


def iso_week(day: str) -> str:
    y, w, _ = datetime.strptime(day, "%Y-%m-%d").isocalendar()
    return f"{y}-W{w:02d}"


# ---------- rule 2: names (screen 32's rule, unchanged) ----------

def norm(s: str) -> str:
    s = (s or "").lower().replace("&", " and ").replace("é", "e")
    s = re.sub(r"[.'()’-]", " ", s)
    s = re.sub(r"\bst\b", "state", s)
    s = re.sub(r"\bsaint\b", "state", s)
    return " ".join(s.split())


def team_names(t: dict) -> list[str]:
    out = [t.get(k) for k in ("location", "displayName", "shortDisplayName", "name", "abbreviation")]
    if t.get("location") and t.get("name"):
        out.append(f"{t['location']} {t['name']}")
    return [norm(x) for x in out if x]


def sim_name(label: str, code: str, t: dict) -> float:
    lab = norm(label)
    best = 0.0
    for n in team_names(t):
        if lab == n:
            return 1.0
        r = difflib.SequenceMatcher(None, lab, n).ratio()
        if n.startswith(lab) or lab.startswith(n):
            r = max(r, 0.9)
        best = max(best, r)
    if code and (t.get("abbreviation") or "").upper() == code.upper():
        best = max(best, 0.95)
    return best


def ev_date(event_ticker: str) -> str | None:
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)", event_ticker)
    return f"20{m.group(1)}{MON[m.group(2)]:02d}{m.group(3)}" if m and m.group(2) in MON else None


# ---------- phase: list ----------

KEEP = ("ticker", "event_ticker", "yes_sub_title", "close_time", "settlement_ts", "result",
        "settlement_value_dollars", "status")


def kalshi_listing() -> list[dict]:
    p = WORK / "listing_full.json.gz"
    if p.exists():
        return rgz(p)
    rows = []
    for s in SER:
        cur = None
        for _ in range(400):
            q = {"series_ticker": s, "status": "settled", "limit": 1000,
                 "min_close_ts": ts(P["close_from"]), "max_close_ts": ts(P["close_to"]) - 1}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            rows += [{"series": s, **{k: m.get(k) for k in KEEP}} for m in r.get("markets", [])]
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    rows = [m for m in rows if m.get("close_time") and ts(P["close_from"]) <= ts(m["close_time"]) < ts(P["close_to"])]
    wgz(p, rows)
    return rows


def compact_game(e: dict) -> dict:
    comp = (e.get("competitions") or [{}])[0]
    return {"id": e.get("id"), "date": e.get("date"),
            "completed": bool(((e.get("status") or {}).get("type") or {}).get("completed")),
            "teams": [{"homeAway": x.get("homeAway"),
                       "team": {k: (x.get("team") or {}).get(k) for k in
                                ("location", "displayName", "shortDisplayName", "name", "abbreviation")}}
                      for x in (comp.get("competitors") or [])]}


def scoreboard(s: str, d: str, t0: float) -> list[dict] | None:
    p = WORK / "sb" / f"{s}-{d}.json.gz"
    if p.exists():
        return rgz(p)
    if time.monotonic() - t0 > T_LIMIT_S:
        return None
    games = []
    for g in (SER[s]["groups"] or [None]):
        q = {"dates": d, "limit": 300}
        if g:
            q["groups"] = g
        games += [compact_game(e) for e in (get_retry(f"{ESPN}/{SER[s]['espn']}/scoreboard", **q).get("events") or [])]
    wgz(p, games)
    return games


def cmd_list() -> int:
    rate()
    t0 = time.monotonic()
    rows = kalshi_listing()
    ev = defaultdict(list)
    for m in rows:
        ev[(m["series"], m["event_ticker"])].append(m)
    kept = {k: v for k, v in ev.items() if len(v) == 2}
    dates = sorted({(k[0], ev_date(k[1])) for k in kept if ev_date(k[1])})
    boards, missing = {}, 0
    for s, d in dates:
        b = scoreboard(s, d, t0)
        if b is None:
            missing += 1
        else:
            boards[(s, d)] = b
    if missing:
        print(json.dumps({"phase": "list", "status": "incomplete", "scoreboards_left": missing,
                          "scoreboards_done": len(boards)}))
        return 0
    cand, why = {}, Counter()
    for (s, et), ms in sorted(kept.items()):
        d = ev_date(et)
        games = [g for g in boards.get((s, d), []) if len(g["teams"]) == 2]
        a, b = sorted(ms, key=lambda m: m["ticker"])
        ca, cb = a["ticker"].rsplit("-", 1)[-1], b["ticker"].rsplit("-", 1)[-1]
        scored = []
        for g in games:
            t0_, t1_ = g["teams"][0]["team"], g["teams"][1]["team"]
            s01 = min(sim_name(a["yes_sub_title"] or "", ca, t0_), sim_name(b["yes_sub_title"] or "", cb, t1_))
            s10 = min(sim_name(a["yes_sub_title"] or "", ca, t1_), sim_name(b["yes_sub_title"] or "", cb, t0_))
            if s01 >= s10:
                scored.append((s01, g, {a["ticker"]: 0, b["ticker"]: 1}))
            else:
                scored.append((s10, g, {a["ticker"]: 1, b["ticker"]: 0}))
        scored.sort(key=lambda x: -x[0])
        if not scored:
            why["no_espn_games_that_date"] += 1
            continue
        best, second = scored[0], (scored[1][0] if len(scored) > 1 else 0.0)
        if best[0] < P["match_min"] or best[0] - second < P["match_margin"]:
            why["no_match"] += 1
            continue
        if not best[1]["completed"]:
            why["espn_not_completed"] += 1
            continue
        g = best[1]
        side = {tk: g["teams"][i]["homeAway"] for tk, i in best[2].items()}
        if sorted(side.values()) != ["away", "home"]:
            why["no_home_away"] += 1
            continue
        cand.setdefault((s, g["id"]), []).append(
            {"series": s, "event": et, "espn_id": g["id"], "start": g["date"], "side": side,
             "close": min(ts(m["close_time"]) for m in ms),
             "markets": {m["ticker"]: {"result": m.get("result"), "sv": m.get("settlement_value_dollars"),
                                       "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None,
                                       "close": ts(m["close_time"])} for m in ms}})
    games = []
    for k, v in cand.items():
        if len(v) > 1:
            why["espn_game_claimed_twice"] += len(v)
            continue
        games.append(v[0])
    games.sort(key=lambda g: (g["close"], g["event"]))
    wgz(WORK / "games.json.gz", games)
    out = {"phase": "list", "status": "complete", "markets": len(rows), "events": len(ev), "kept": len(kept),
           "matched": len(games), "unmatched": dict(why), "scoreboards": len(boards),
           "matched_by_series": dict(Counter(g["series"] for g in games))}
    (WORK / "list_counts.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    return 0


# ---------- phase: espn ----------

def compact_summary(sm: dict) -> dict:
    """Rules 3, 4 and 13: the DraftKings moneyline strings, the tip W0 and ESPN's winner (home/away)."""
    dk = None
    for x in sm.get("pickcenter") or []:
        if ((x.get("provider") or {}).get("name") or "") == P["book_provider"]:
            ml = x.get("moneyline") or {}
            h, a = ml.get("home") or {}, ml.get("away") or {}
            dk = {"h_close": (h.get("close") or {}).get("odds"), "a_close": (a.get("close") or {}).get("odds"),
                  "h_open": (h.get("open") or {}).get("odds"), "a_open": (a.get("open") or {}).get("odds")}
            break
    wcs = []
    for p in sm.get("plays") or []:
        if p.get("wallclock"):
            try:
                wcs.append(ts(p["wallclock"]))
            except Exception:  # noqa: BLE001 - an unreadable stamp is skipped
                continue
        if len(wcs) >= int(P["tip_plays"]):
            break
    winner = None
    comps = ((sm.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []
    for x in comps:
        if x.get("winner") is True:
            winner = x.get("homeAway")
    return {"dk": dk, "w0": min(wcs) if wcs else None, "winner": winner}


def load_parts(sub: str) -> dict:
    out = {}
    for p in sorted((WORK / sub).glob("part-*.json.gz")):
        out.update(rgz(p))
    return out


def save_part(sub: str, data: dict) -> None:
    if not data:
        return
    d = WORK / sub
    d.mkdir(parents=True, exist_ok=True)
    k = len(list(d.glob("part-*.json.gz")))
    wgz(d / f"part-{k:04d}.json.gz", data)


def failures(sub: str) -> dict:
    p = WORK / sub / "failed.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_failures(sub: str, f: dict) -> None:
    (WORK / sub).mkdir(parents=True, exist_ok=True)
    (WORK / sub / "failed.json").write_text(json.dumps(f, indent=0))


def cmd_espn() -> int:
    rate()
    t0 = time.monotonic()
    games = rgz(WORK / "games.json.gz")
    done, fail = load_parts("espn"), failures("espn")
    todo = [g for g in games if g["espn_id"] not in done and fail.get(g["espn_id"], 0) < 2]
    buf = {}
    for g in todo:
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        try:
            sm = get_retry(f"{ESPN}/{SER[g['series']]['espn']}/summary", tries=4, event=g["espn_id"])
            buf[g["espn_id"]] = compact_summary(sm)
        except Exception:  # noqa: BLE001 - counted; retried once at the next run of this phase
            fail[g["espn_id"]] = fail.get(g["espn_id"], 0) + 1
            save_failures("espn", fail)
        if len(buf) >= 25:
            save_part("espn", buf)
            buf = {}
    save_part("espn", buf)
    done = load_parts("espn")
    left = [g for g in games if g["espn_id"] not in done and fail.get(g["espn_id"], 0) < 2]
    print(json.dumps({"phase": "espn", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- rule 3: the line ----------

def implied(o) -> float | None:
    s = str(o or "").strip().upper()
    if s in ("EVEN", "EV"):
        return 0.5
    m = re.fullmatch(r"([+-])?(\d+(?:\.\d+)?)", s)
    if not m:
        return None
    v = float(m.group(2))
    if v < 100:
        return None
    return v / (v + 100.0) if m.group(1) == "-" else 100.0 / (v + 100.0)


def no_vig(h, a) -> float | None:
    ih, ia = implied(h), implied(a)
    if ih is None or ia is None or ih + ia <= 0:
        return None
    return ih / (ih + ia)


def needs_candles(g: dict, e: dict | None) -> bool:
    return bool(e and e.get("w0") and e.get("dk") and no_vig(e["dk"]["h_close"], e["dk"]["a_close"]) is not None)


# ---------- phase: candles ----------

def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    games = rgz(WORK / "games.json.gz")
    espn = load_parts("espn")
    done, fail = load_parts("candles"), failures("candles")
    todo = [g for g in games if needs_candles(g, espn.get(g["espn_id"]))
            and g["event"] not in done and fail.get(g["event"], 0) < 2]
    buf = {}
    for g in todo:
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        w0 = int(espn[g["espn_id"]]["w0"])
        b = w0 - w0 % 60
        a = b - int(P["candle_lookback_s"])
        try:
            r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(sorted(g["markets"])),
                          start_ts=a, end_ts=b, period_interval=1)
            got = {}
            for m in r.get("markets", []):
                got[m["market_ticker"]] = [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")),
                                            dollars(cd.get("yes_ask"))]
                                           for cd in (m.get("candlesticks") or []) if cd.get("end_period_ts")]
            for tk in g["markets"]:
                got.setdefault(tk, [])
            buf[g["event"]] = got
        except urllib.error.HTTPError as ex:
            if ex.code == 400:   # a window the API refuses (e.g. markets not yet open): no quote to read
                buf[g["event"]] = {tk: [] for tk in g["markets"]}
            else:
                fail[g["event"]] = fail.get(g["event"], 0) + 1
                save_failures("candles", fail)
        except Exception:  # noqa: BLE001
            fail[g["event"]] = fail.get(g["event"], 0) + 1
            save_failures("candles", fail)
        if len(buf) >= 50:
            save_part("candles", buf)
            buf = {}
    save_part("candles", buf)
    done = load_parts("candles")
    left = [g for g in games if needs_candles(g, espn.get(g["espn_id"]))
            and g["event"] not in done and fail.get(g["event"], 0) < 2]
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- phase: sim ----------

class Quotes:
    def __init__(self, rows: list):
        rows = sorted(rows, key=lambda r: r[0])
        self.end = [r[0] for r in rows]
        self.rows = rows

    def at(self, t: int):
        """Rule 5: the last candle ending at or before t and after t - quote_max_age_s: (bid, ask) or None."""
        i = bisect.bisect_right(self.end, t) - 1
        if i < 0 or self.end[i] <= t - int(P["quote_max_age_s"]):
            return None
        return self.rows[i][1], self.rows[i][2]


def valid(x) -> bool:
    return x is not None and 0 < x < 1


def fee(q: float, n: int) -> float:
    return math.ceil(round(float(P["fee_rate"]) * float(P["fee_mult"]) * n * q * (1 - q) * 100, 9)) / 100.0


def back_price(qx, qy):
    """Rule 6: (price, route) to back team X from X's and Y's (bid, ask) quotes; route 'yes' or 'no'."""
    opts = []
    if qx and valid(qx[1]):
        opts.append((qx[1], "yes"))
    if qy and valid(qy[0]):
        opts.append((round(1.0 - qy[0], 6), "no"))
    if not opts:
        return None
    opts.sort(key=lambda o: (o[0], 0 if o[1] == "yes" else 1))
    return opts[0]


def mid(q):
    return (q[0] + q[1]) / 2 if q and valid(q[0]) and valid(q[1]) else None


def payout_yes(m: dict) -> float | None:
    if m.get("result") == "yes":
        return 1.0
    if m.get("result") == "no":
        return 0.0
    try:
        return float(m.get("sv"))
    except (TypeError, ValueError):
        return None


def tape_evidence(ticker: str, side: str, q: float, a: int, b: int, cache: dict) -> float | None:
    """Rule 10: contracts takers bought on `side` of `ticker` at a price <= q in [a, b]. None if the read failed."""
    key = f"{ticker}|{a}|{b}"
    if key not in cache:
        rows, cur = [], None
        try:
            for _ in range(50):
                prm = {"ticker": ticker, "min_ts": a, "max_ts": b, "limit": 1000}
                if cur:
                    prm["cursor"] = cur
                r = get_retry(f"{K}/markets/trades", tries=4, **prm)
                for t in r.get("trades") or []:
                    yp = t.get("yes_price_dollars")
                    yp = float(yp) if yp not in (None, "") else (float(t["yes_price"]) / 100 if t.get("yes_price") is not None else None)
                    npr = t.get("no_price_dollars")
                    npr = float(npr) if npr not in (None, "") else (float(t["no_price"]) / 100 if t.get("no_price") is not None else None)
                    n = t.get("count_fp")
                    n = float(n) if n not in (None, "") else float(t.get("count") or 0)
                    ct = t.get("created_time")
                    rows.append([t.get("taker_side"), yp, npr, n, ts(ct) if ct else None])
                cur = r.get("cursor")
                if not cur or not r.get("trades"):
                    break
        except Exception:  # noqa: BLE001 - recorded as failed: no position can be sized
            return None
        cache[key] = rows
    tot = 0.0
    for sd, yp, npr, n, t in cache[key]:
        if t is not None and not (a <= t <= b):
            continue
        if sd != side:
            continue
        px = yp if side == "yes" else npr
        if px is not None and px <= q + 1e-9:
            tot += n
    return tot


def cmd_sim() -> int:
    rate()
    games = rgz(WORK / "games.json.gz")
    espn, candles = load_parts("espn"), load_parts("candles")
    efail, cfail = failures("espn"), failures("candles")
    left_e = [g for g in games if g["espn_id"] not in espn and efail.get(g["espn_id"], 0) < 2]
    left_c = [g for g in games if needs_candles(g, espn.get(g["espn_id"]))
              and g["event"] not in candles and cfail.get(g["event"], 0) < 2]
    if left_e or left_c:
        print(json.dumps({"phase": "sim", "status": "waiting", "espn_left": len(left_e), "candles_left": len(left_c)}))
        return 3
    C = int(P["contracts"])
    cnt = Counter()
    mism_n = mism_bad = 0
    far_n = far_bad = 0
    briers = []        # (book - kalshi, day, book, kalshi)
    sigs = []
    open_arm = []
    for g in games:
        cnt["matched"] += 1
        e = espn.get(g["espn_id"])
        if e is None:
            cnt["espn_failed"] += 1
            continue
        home_tk = next(tk for tk, s in g["side"].items() if s == "home")
        away_tk = next(tk for tk, s in g["side"].items() if s == "away")
        mh = g["markets"][home_tk]
        if e.get("winner") in ("home", "away") and mh.get("result") in ("yes", "no"):
            mism_n += 1
            if (e["winner"] == "home") != (mh["result"] == "yes"):
                mism_bad += 1
        if not e.get("w0"):
            cnt["no_wallclock"] += 1
            continue
        dk = e.get("dk") or {}
        ph = no_vig(dk.get("h_close"), dk.get("a_close")) if dk else None
        if ph is None:
            cnt["no_line"] += 1
            continue
        cnt["with_line"] += 1
        cd = candles.get(g["event"])
        if cd is None:
            cnt["candles_failed"] += 1
            continue
        w0 = int(e["w0"])
        T = (w0 - int(P["decide_before_tip_s"])) // 60 * 60
        F = T + int(P["fill_delay_s"])
        qs = {tk: Quotes(cd.get(tk) or []) for tk in g["markets"]}
        qh, qa = qs[home_tk].at(T), qs[away_tk].at(T)
        mh_mid = mid(qh)
        if mh_mid is not None:
            far_n += 1
            if abs(ph - mh_mid) > float(P["line_far"]) + 1e-12:
                far_bad += 1
            yh = payout_yes(mh)
            if mh.get("result") in ("yes", "no"):
                b_book, b_k = (ph - yh) ** 2, (mh_mid - yh) ** 2
                briers.append((b_book - b_k, et_day(T), b_book, b_k))
        teams = {"home": (home_tk, away_tk, ph), "away": (away_tk, home_tk, 1.0 - ph)}
        best = None
        any_price = False
        for nm in ("home", "away"):
            xt, yt, px = teams[nm]
            bp = back_price(qs[xt].at(T), qs[yt].at(T))
            if bp is None:
                continue
            any_price = True
            a, route = bp
            if not (float(P["price_min"]) - 1e-9 <= a <= float(P["price_max"]) + 1e-9):
                continue
            ed = px - a - fee(a, C) / C
            if ed >= float(P["edge_min"]) - 1e-9 and (best is None or ed > best[0] + 1e-12):
                best = (ed, nm, a, route)
        # open-line arm (information only)
        po = no_vig(dk.get("h_open"), dk.get("a_open"))
        if po is not None:
            for nm, px in (("home", po), ("away", 1.0 - po)):
                xt, yt, _ = teams[nm]
                bp = back_price(qs[xt].at(T), qs[yt].at(T))
                if bp and float(P["price_min"]) - 1e-9 <= bp[0] <= float(P["price_max"]) + 1e-9 and \
                        px - bp[0] - fee(bp[0], C) / C >= float(P["edge_min"]) - 1e-9:
                    bq = back_price(qs[xt].at(F), qs[yt].at(F))
                    if bq and bq[1] == bp[1] and bq[0] <= bp[0] + float(P["limit_add"]) + 1e-9:
                        mk = xt if bq[1] == "yes" else yt
                        py = payout_yes(g["markets"][mk])
                        if py is not None:
                            pay = py if bq[1] == "yes" else 1.0 - py
                            open_arm.append((pay - bq[0]) - fee(bq[0], C) / C)
                    break
        if not any_price:
            cnt["no_quote_at_T"] += 1
            continue
        cnt["with_line_and_quote"] += 1
        if best is None:
            continue
        cnt["signals"] += 1
        ed, nm, a, route = best
        xt, yt, px = teams[nm]
        if not all(g["markets"][tk]["close"] > F for tk in g["markets"]):
            cnt["closed"] += 1
            continue
        qxF, qyF = qs[xt].at(F), qs[yt].at(F)
        if route == "yes":
            q = qxF[1] if qxF and valid(qxF[1]) else None
        else:
            q = round(1.0 - qyF[0], 6) if qyF and valid(qyF[0]) else None
        if q is None:
            cnt["no_quote_at_fill"] += 1
            continue
        if q > a + float(P["limit_add"]) + 1e-9:
            cnt["moved"] += 1
            continue
        sigs.append({"g": g, "nm": nm, "xt": xt, "yt": yt, "px": px, "a": a, "ed": ed, "route": route, "q": q,
                     "T": T, "F": F, "qxF": qxF, "qyF": qyF})
    # rule 10: tape evidence (only trades before F)
    tcache_p = WORK / "tape_cache.json.gz"
    tcache = rgz(tcache_p) if tcache_p.exists() else {}
    for s in sigs:
        mk, side = (s["xt"], "yes") if s["route"] == "yes" else (s["yt"], "no")
        ev = tape_evidence(mk, side, s["q"], s["F"] - int(P["evidence_window_s"]), s["F"], tcache)
        s["evidence"] = ev
    wgz(tcache_p, tcache)
    # rule 11: bank, in order of F
    sigs.sort(key=lambda s: (s["F"], s["g"]["event"]))
    open_pos, pos = [], []
    for s in sigs:
        if s["evidence"] is None:
            cnt["tape_failed"] += 1
            continue
        n = int(math.floor(min(float(C), s["evidence"]) + 1e-9))
        if n < 1:
            cnt["no_size"] += 1
            continue
        cost = n * s["q"] + fee(s["q"], n)
        open_pos = [o for o in open_pos if o[0] > s["F"]]
        if sum(o[1] for o in open_pos) + cost > float(P["bank_usd"]) + 1e-9:
            cnt["cap"] += 1
            continue
        g = s["g"]
        mk = s["xt"] if s["route"] == "yes" else s["yt"]
        m = g["markets"][mk]
        settle = m.get("settle") or (m["close"] + int(P["settle_fallback_s"]))
        open_pos.append((settle, cost))
        py = payout_yes(m)
        if py is None:
            cnt["no_payout"] += 1
            open_pos.pop()
            continue
        pay = py if s["route"] == "yes" else 1.0 - py
        qs_ = min(s["q"] + float(P["stress_add"]), 0.999)
        pnl = n * (pay - s["q"]) - fee(s["q"], n)
        pnl_s = n * (pay - qs_) - fee(qs_, n)
        # gain before costs: the route market's midpoint at F, no fee
        if s["route"] == "yes":
            md = mid(s["qxF"])
        else:
            md = (1.0 - mid(s["qyF"])) if mid(s["qyF"]) is not None else None
        pnl_mid = n * (pay - md) if md is not None else None
        # placebo: the other team at its back price at F
        bpo = back_price(s["qyF"], s["qxF"])
        pl = None
        if bpo:
            mko = s["yt"] if bpo[1] == "yes" else s["xt"]
            pyo = payout_yes(g["markets"][mko])
            if pyo is not None:
                payo = pyo if bpo[1] == "yes" else 1.0 - pyo
                pl = n * (payo - bpo[0]) - fee(bpo[0], n)
        day = et_day(s["T"])
        pos.append({"event": g["event"], "league": SER[g["series"]]["league"], "team": s["nm"], "route": s["route"],
                    "T": s["T"], "day": day, "week": iso_week(day), "p_book": round(s["px"], 4), "a": s["a"],
                    "q": s["q"], "edge": round(s["ed"], 4), "n": n, "evidence": s["evidence"], "pay": pay,
                    "pnl": round(pnl, 4), "pnl_stress": round(pnl_s, 4),
                    "pnl_mid": None if pnl_mid is None else round(pnl_mid, 4),
                    "placebo": None if pl is None else round(pl, 4)})
    months = float(P["window_days"]) / float(P["month_days"])
    bank = float(P["bank_usd"])
    pn = [p["pnl"] for p in pos]
    tot, tot_s = sum(pn), sum(p["pnl_stress"] for p in pos)
    m_, t_cl = c.clustered_t(pn, [p["day"] for p in pos]) if len(pn) >= 2 else (None, None)
    _, t_iid = c.mean_t(pn) if len(pn) >= 2 else (None, None)

    def pctm(x):
        return x / bank / months * 100.0

    wo = []
    if pos:
        wo.append(tot - max(pn))
        for key in ("day", "week"):
            agg = defaultdict(float)
            for p in pos:
                agg[p[key]] += p["pnl"]
            wo.append(tot - max(agg.values()))
    by = lambda key: {k: {"n": len(v), "pnl": round(sum(x["pnl"] for x in v), 2)}   # noqa: E731
                      for k, v in sorted(_grp(pos, key).items())}
    for p in pos:
        p["edge_band"] = "3-5c" if p["edge"] < 0.05 else ("5-10c" if p["edge"] < 0.10 else ">=10c")
    bd = [b[0] for b in briers]
    _, bt = c.clustered_t(bd, [b[1] for b in briers]) if len(bd) >= 2 else (None, None)
    won = [p for p in pos if p["pay"] >= 0.5]
    mids = [p["pnl_mid"] for p in pos if p["pnl_mid"] is not None]
    pls = [p["placebo"] for p in pos if p["placebo"] is not None]
    matched = cnt["matched"]
    metrics = {
        "units": len(pos),
        "t": round(t_cl, 4) if t_cl is not None else 0.0,
        "pct_month": round(pctm(tot), 4),
        "stress_pct_month": round(pctm(tot_s), 4),
        "pct_month_without_best": round(pctm(min(wo)), 4) if wo else 0.0,
        "usd_month": round(tot / months, 2),
        "bank_usd": bank,
        "mismatch_share": round(mism_bad / mism_n, 4) if mism_n else 1.0,
        "line_far_share": round(far_bad / far_n, 4) if far_n else 1.0,
        "espn_failed_share": round(cnt["espn_failed"] / matched, 4) if matched else 1.0,
        "candles_failed_share": round(cnt["candles_failed"] / matched, 4) if matched else 1.0,
        "t_iid": round(t_iid, 4) if t_iid is not None else None,
        "pnl_usd": round(tot, 2),
        "pnl_stress_usd": round(tot_s, 2),
        "signal_share": round(cnt["signals"] / cnt["with_line_and_quote"], 4) if cnt["with_line_and_quote"] else None,
        "brier_book": round(sum(b[2] for b in briers) / len(briers), 5) if briers else None,
        "brier_kalshi": round(sum(b[3] for b in briers) / len(briers), 5) if briers else None,
        "brier_book_minus_kalshi": round(sum(bd) / len(bd), 5) if bd else None,
        "brier_diff_t": round(bt, 3) if bt is not None else None,
        "brier_games": len(briers),
        "win_rate": round(len(won) / len(pos), 4) if pos else None,
        "mean_fill": round(sum(p["q"] for p in pos) / len(pos), 4) if pos else None,
        "win_minus_fill_cents": round(100 * (len(won) / len(pos) - sum(p["q"] for p in pos) / len(pos)), 3) if pos else None,
        "pnl_mid_usd": round(sum(mids), 2) if mids else None,
        "placebo_usd": round(sum(pls), 2) if pls else None,
        "placebo_n": len(pls),
        "open_arm_n": len(open_arm),
        "open_arm_mean_per_contract": round(sum(open_arm) / len(open_arm), 5) if open_arm else None,
        "max_contracts": max((p["n"] for p in pos), default=0),
        "dates": len({p["day"] for p in pos}),
    }
    out = {"metrics": metrics, "counts": dict(cnt), "mismatch": [mism_bad, mism_n], "line_far": [far_bad, far_n],
           "months": months, "by_league": by("league"), "by_edge_band": by("edge_band"), "by_route": by("route"),
           "without_best": [round(x, 2) for x in wo], "positions": pos}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"phase": "sim", "status": "complete", "metrics": metrics, "counts": dict(cnt)}))
    return 0


def _grp(rows, key):
    d = defaultdict(list)
    for r in rows:
        d[r[key]].append(r)
    return d


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"list": cmd_list, "espn": cmd_espn, "candles": cmd_candles, "sim": cmd_sim}.get(cmd)
    if not fn:
        print(__doc__)
        return 2
    return fn()


if __name__ == "__main__":
    raise SystemExit(main())
