"""Counts only (no prices, no outcomes): candidate markets, events, series, categories and quote chunks of screen 28."""
import importlib.util
from collections import Counter

from lab import common as c

spec = importlib.util.spec_from_file_location("s28", c.ROOT / "screens" / "2026-11-30-kalshi-yes-premium" / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
rows = s.candidates()
print(f"candidates {len(rows)}, events {len({x['ev'] for x in rows})}, series {len({x['s'] for x in rows})}, "
      f"chunks {len(s.chunks(rows))}")
print("by category:", dict(Counter(x["cat"] for x in rows).most_common()))
print("quote files:", len(list((s.LOGS / "quotes").glob("*.json.gz"))) if (s.LOGS / "quotes").exists() else 0)
