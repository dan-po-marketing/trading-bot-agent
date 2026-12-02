"""Coverage probe 2 for family R (partly published outcomes): do the public sources behind Kalshi's weekly series answer
keyless from a GitHub runner?

Reachability only: HTTP status, bytes, and a count of table rows or records. It parses and prints no published
number (those numbers decide the markets' outcomes). Output: work/probe2.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-partly-published/probe2.py
"""
from __future__ import annotations

import json
import time
import urllib.error

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-partly-published"
SOURCES = {
    "tsa_checkpoint_volumes": "https://www.tsa.gov/travel/passenger-volumes",
    "aaa_gas_prices": "https://gasprices.aaa.com/",
    "eia_weekly_gasoline": "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMM_EPM0_PTE_NUS_DPG&f=W",
    "mta_daily_ridership_count": "https://data.ny.gov/resource/vxuj-8kew.json?$select=count(*)",
    "rcp_trump_approval": "https://www.realclearpolling.com/polls/approval/donald-trump/approval-rating",
}


def main() -> None:
    out = {}
    for name, url in SOURCES.items():
        t0 = time.monotonic()
        try:
            txt = c.get_text(url)
            out[name] = {"status": 200, "bytes": len(txt), "table_rows": txt.count("<tr"),
                         "json_records": (len(json.loads(txt)) if txt.lstrip().startswith("[") else None),
                         "seconds": round(time.monotonic() - t0, 1)}
        except urllib.error.HTTPError as e:
            out[name] = {"status": e.code, "seconds": round(time.monotonic() - t0, 1)}
        except Exception as e:  # noqa: BLE001 - a refusal is the answer
            out[name] = {"status": None, "error": repr(e)[:120], "seconds": round(time.monotonic() - t0, 1)}
        print(name, out[name])
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe2.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
