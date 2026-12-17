"""Model-replay pilot: collect free public data for the events in events_in.json (Daniel's go, 2026-12-17).

Per event: Kalshi event record and each shown market's wording and rules, hourly bid/ask candles for the 24 hours
before the decision hour T, and news headlines from the 14 days before T (GDELT DOC API, Google News RSS).
Keyless GETs only. Nothing here reads or writes outcomes, prices after T, or anything on main.
Output: pilot/model-replay/out/{kalshi,gdelt,gnews}/<event>.json.gz, one file per event, skipped if present, so a
cut run resumes; out/summary.json counts.

The news query is built mechanically from the event title by terms() before any fetch; the rule is this file."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
K = "https://api.elections.kalshi.com/trade-api/v2"
UA = {"User-Agent": "model-replay-pilot/1.0 (research, keyless)"}
UTC = dt.timezone.utc
T0 = time.monotonic()
LIMIT_S = 150 * 60
NEWS_DAYS = 14
KEEP_M = ("ticker", "event_ticker", "market_type", "title", "subtitle", "yes_sub_title", "no_sub_title", "open_time",
          "expected_expiration_time", "rules_primary", "rules_secondary", "early_close_condition", "strike_type",
          "floor_strike", "cap_strike", "custom_strike", "functional_strike", "response_price_units")


class Rate:
    def __init__(self, per_s: float):
        self.gap, self.next, self.lock = 1.0 / per_s, 0.0, threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        time.sleep(max(0.0, t - now))


RK, RG, RN = Rate(4.0), Rate(1 / 5.5), Rate(0.5)


def get(url: str, rate: Rate, tries: int = 5) -> tuple[int, bytes]:
    for k in range(tries):
        rate.wait()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404):
                return e.code, e.read()[:300]
            if k == tries - 1:
                return e.code, e.read()[:300]
        except Exception as e:  # noqa: BLE001 - transient network error, retried
            if k == tries - 1:
                return -1, repr(e)[:300].encode()
        time.sleep(5 * (k + 1))
    return -1, b""


def wgz(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj).encode()))
    tmp.replace(p)


def rgz(p: Path):
    return json.loads(gzip.decompress(p.read_bytes()))


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", s)


def P(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def price(d):
    if not d:
        return None
    s = d.get("close_dollars")
    if s in (None, ""):
        s = d.get("close")
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


def clean(m: dict) -> dict:
    """Wording and rules only: no result, close time, settlement or later price fields."""
    return {k: m.get(k) for k in KEEP_M if m.get(k) not in (None, "")}


# ---------- Kalshi ----------

def kalshi_event(e: dict) -> str:
    p = OUT / "kalshi" / f"{safe(e['event'])}.json.gz"
    if p.exists():
        return "skip"
    if time.monotonic() - T0 > LIMIT_S:
        return "time"
    rec = {"event": e["event"], "T": e["T"], "event_record": None, "markets": {}, "errors": []}
    for u in (f"{K}/events/{e['event']}", f"{K}/historical/events/{e['event']}"):
        code, body = get(u, RK)
        if code == 200:
            j = json.loads(body)
            ev = j.get("event") or {}
            rec["event_record"] = {k: ev.get(k) for k in ("event_ticker", "series_ticker", "title", "sub_title",
                                                          "category", "mutually_exclusive", "strike_period")}
            break
        rec["errors"].append([u.split("/trade-api/v2")[1], code])
    t = int(P(e["T"]).timestamp())
    for m in e["markets"]:
        tk = m["ticker"]
        tq = urllib.parse.quote(tk, safe="")
        routes = ["historical/markets", "markets"] if m["route"] == "historical/markets" else ["markets",
                                                                                              "historical/markets"]
        det = None
        for r in routes:
            code, body = get(f"{K}/{r}/{tq}", RK)
            if code == 200:
                det = clean(json.loads(body).get("market") or {})
                break
        if det is None:
            rec["errors"].append([tk, "detail", code])
        cd = None
        if m["score"]:
            hist = f"{K}/historical/markets/{tq}/candlesticks"
            live = f"{K}/series/{e['series']}/markets/{tq}/candlesticks"
            for u in ([hist, live] if m["route"] == "historical/markets" else [live, hist]):
                code, body = get(f"{u}?start_ts={t - 86400}&end_ts={t}&period_interval=60", RK)
                if code == 200:
                    cd = sorted(([int(c["end_period_ts"]), price(c.get("yes_bid")), price(c.get("yes_ask"))]
                                 for c in (json.loads(body).get("candlesticks") or []) if c.get("end_period_ts")
                                 and int(c["end_period_ts"]) <= t), key=lambda r: r[0])
                    break
            if cd is None:
                rec["errors"].append([tk, "candles", code])
        rec["markets"][tk] = {"detail": det, "candles": cd, "score": m["score"], "open_time": m["open_time"]}
    wgz(p, rec)
    return "done"


# ---------- news ----------

STOP = set("""a an the of in on at to for by with from and or vs versus will would be is are was were been who what
which when where how many much does do did any this that than more less over under above below before after between
during next new first last most least top win wins won winner winning kalshi market markets yes no not its their his
her there these those per each every week weekly month monthly day daily year yearly peak max maximum min minimum
total number count announce announced say says said happen happens other another anyone someone people through
today tomorrow tonight officially try tries outcome publicly appear""".split())


def terms(title: str) -> list[str]:
    """Rule frozen before any fetch: content words of the event title (letters, length >= 3, not a stopword),
    capitalised ones first in title order, then the rest in title order; at most 4."""
    toks = re.findall(r"[A-Za-z][A-Za-z'&.-]*[A-Za-z]", title or "")
    toks = [w.strip(".'") for w in toks]
    toks = [w for w in toks if len(w) >= 3 and w.lower() not in STOP]
    seen, out = set(), []
    for w in [w for w in toks if w[0].isupper()] + [w for w in toks if not w[0].isupper()]:
        if w.lower() not in seen:
            seen.add(w.lower())
            out.append(w)
    return out[:4]


def title_of(e: dict) -> str:
    p = OUT / "kalshi" / f"{safe(e['event'])}.json.gz"
    if not p.exists():
        return ""
    rec = rgz(p)
    t = (rec.get("event_record") or {}).get("title")
    if t:
        return t
    for m in rec["markets"].values():
        if m.get("detail") and m["detail"].get("title"):
            return m["detail"]["title"]
    return ""


def gdelt(e: dict) -> str:
    p = OUT / "gdelt" / f"{safe(e['event'])}.json.gz"
    if p.exists():
        return "skip"
    if time.monotonic() - T0 > LIMIT_S:
        return "time"
    T = P(e["T"])
    a = (T - dt.timedelta(days=NEWS_DAYS)).strftime("%Y%m%d%H%M%S")
    b = T.strftime("%Y%m%d%H%M%S")
    tw = terms(title_of(e))
    rec = {"event": e["event"], "T": e["T"], "tries": [], "articles": []}
    for n in (len(tw), 3, 2):
        if n < 1 or n > len(tw) or any(x["n"] == n for x in rec["tries"]):
            continue
        q = " ".join(tw[:n]) + " sourcelang:english"
        u = ("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
            {"query": q, "mode": "ArtList", "maxrecords": 75, "format": "json", "sort": "datedesc",
             "startdatetime": a, "enddatetime": b}))
        code, body = get(u, RG, tries=3)
        arts, note = [], None
        try:
            j = json.loads(body) if code == 200 and body.strip() else {}
            for x in j.get("articles") or []:
                sd = x.get("seendate") or ""
                try:
                    st = dt.datetime.strptime(sd, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
                except ValueError:
                    continue
                if st < T:
                    arts.append({"title": x.get("title"), "domain": x.get("domain"), "seendate": st.isoformat(),
                                 "language": x.get("language")})
        except ValueError:
            note = body[:200].decode("utf-8", "replace")
        rec["tries"].append({"n": n, "query": q, "code": code, "count": len(arts), "note": note})
        if arts:
            rec["articles"] = arts
            break
    wgz(p, rec)
    return "done"


def gnews(e: dict) -> str:
    p = OUT / "gnews" / f"{safe(e['event'])}.json.gz"
    if p.exists():
        return "skip"
    if time.monotonic() - T0 > LIMIT_S:
        return "time"
    T = P(e["T"])
    tw = terms(title_of(e))
    rec = {"event": e["event"], "T": e["T"], "tries": [], "items": []}
    for n in (len(tw), 3, 2):
        if n < 1 or n > len(tw) or any(x["n"] == n for x in rec["tries"]):
            continue
        q = (" ".join(tw[:n]) + f" after:{(T - dt.timedelta(days=NEWS_DAYS)).date()} before:{T.date()}")
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"})
        code, body = get(u, RN, tries=3)
        items, note = [], None
        try:
            root = ET.fromstring(body) if code == 200 else None
            for it in (root.iter("item") if root is not None else []):
                try:
                    pd = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(UTC)
                except (TypeError, ValueError):
                    continue
                if pd < T:
                    src = it.find("source")
                    items.append({"title": it.findtext("title"), "source": src.text if src is not None else None,
                                  "pubDate": pd.isoformat()})
        except ET.ParseError:
            note = body[:200].decode("utf-8", "replace")
        rec["tries"].append({"n": n, "query": q, "code": code, "count": len(items), "note": note})
        if items:
            rec["items"] = items
            break
    wgz(p, rec)
    return "done"


def run(fn, items, workers):
    from collections import Counter
    res = Counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(lambda x: _safe(fn, x), items):
            res[r] += 1
    return dict(res)


def _safe(fn, x):
    try:
        return fn(x)
    except Exception as e:  # noqa: BLE001 - counted; nothing written, so a rerun retries it
        print("error", fn.__name__, x["event"], repr(e)[:160], flush=True)
        return "error"


def main():
    events = json.loads((HERE / "events_in.json").read_text())
    s = {"started": dt.datetime.now(UTC).isoformat(), "events": len(events)}
    s["kalshi"] = run(kalshi_event, events, 4)
    print("kalshi", s["kalshi"], flush=True)
    out = {}
    th = [threading.Thread(target=lambda: out.__setitem__("gdelt", run(gdelt, events, 1))),
          threading.Thread(target=lambda: out.__setitem__("gnews", run(gnews, events, 1)))]
    for t in th:
        t.start()
    for t in th:
        t.join()
    s.update(out)
    s["finished"] = dt.datetime.now(UTC).isoformat()
    s["minutes"] = round((time.monotonic() - T0) / 60, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(s, indent=1))
    print(json.dumps(s), flush=True)


if __name__ == "__main__":
    main()
