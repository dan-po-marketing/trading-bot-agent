"""Coverage probe (before any freeze): the rules text of one "hit" market per ticker in `pm-stock-hit`.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/probe_rules.py

Keeps only `description`, `resolutionSource`, `question`, `endDate`, `startDate` of each market from Gamma; never a
price, a volume or an outcome. Output: printed text and work/probe_rules.json."""
from __future__ import annotations

from lab import books
from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"
WORK = HERE / "work"
GAMMA = "https://gamma-api.polymarket.com"
KEEP = ("question", "description", "resolutionSource", "endDate", "startDate", "orderMinSize",
        "orderPriceMinTickSize")


def main() -> None:
    WORK.mkdir(exist_ok=True)
    meta = books.markets("pm-stock-hit")
    one = {}
    for mid, m in sorted(meta.items(), key=lambda kv: (str(kv[1].get("week_of")), str(kv[0]))):
        if m.get("week_of") == "2026-12-14" and m.get("ticker") not in one:
            one[m.get("ticker")] = mid
    out = {}
    for tk, mid in sorted(one.items()):
        try:
            r = c.get(f"{GAMMA}/markets/{mid}")
            out[tk] = {k: r.get(k) for k in KEEP}
        except Exception as e:  # noqa: BLE001
            out[tk] = {"error": repr(e)[:200]}
    shown = set()
    for tk, r in out.items():
        d = (r.get("description") or "")
        key = d[:80]
        print("==", tk, r.get("resolutionSource"), r.get("question"), r.get("orderPriceMinTickSize"))
        if tk in ("AAPL", "SPCX", "SKHY", "XAUUSD", "NG", "DXY", "EWY", "OPEN") or key not in shown:
            print(d[:2500])
        shown.add(key)
    c.write_json(WORK / "probe_rules.json", out)


if __name__ == "__main__":
    main()
