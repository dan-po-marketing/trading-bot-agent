"""Coverage probe (before any freeze): Yahoo chart API coverage for the equity tickers of `pm-stock-hit`.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/probe_yahoo.py

Keeps per ticker only: HTTP status, the number of 5-minute regular-hours bars in 2026-12-03..12-24, the number of
daily bars, the first bar time and the count of split events. Never a price. Output: printed, work/probe_yahoo.json."""
from __future__ import annotations

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"
WORK = HERE / "work"
Y = "https://query1.finance.yahoo.com/v8/finance/chart/"
TICKERS = ["AAPL", "ABNB", "AMZN", "COIN", "EWY", "GOOGL", "HOOD", "META", "MSFT", "MSTR", "MU", "NFLX", "NVDA",
           "OPEN", "PLTR", "RKLB", "SKHY", "SPCX", "SPY", "TSLA"]
A, B = 1796256000, 1798156800  # 2026-12-03 00:00 UTC .. 2026-12-25 00:00 UTC


def main() -> None:
    WORK.mkdir(exist_ok=True)
    out = {}
    for tk in TICKERS:
        row = {}
        try:
            r = c.get(Y + tk, interval="5m", range="60d", includePrePost="false", events="split")
            q = r["chart"]["result"][0]
            ts = q.get("timestamp") or []
            row["bars5"] = sum(1 for t in ts if A <= t < B)
            row["first5"] = ts[0] if ts else None
            row["splits5"] = len(((q.get("events") or {}).get("splits") or {}))
            r = c.get(Y + tk, interval="1d", range="6mo", events="split")
            q = r["chart"]["result"][0]
            row["bars1d"] = len(q.get("timestamp") or [])
            row["splits1d"] = len(((q.get("events") or {}).get("splits") or {}))
        except Exception as e:  # noqa: BLE001
            row["error"] = repr(e)[:200]
        out[tk] = row
        print(tk, row)
    c.write_json(WORK / "probe_yahoo.json", out)


if __name__ == "__main__":
    main()
