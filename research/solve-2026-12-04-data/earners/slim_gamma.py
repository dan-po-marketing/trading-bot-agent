"""Shrink out/gamma.json to the fields the analysis uses, with the category precomputed (no requests)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s5_analyze import category  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
G = json.load(open(OUT / "gamma.json"))
S = {cid: {"closed": g.get("closed"), "closed_time": g.get("closed_time"), "prices": g.get("prices"),
           "tokens": g.get("tokens"), "slug": g.get("slug"), "cat": category(g.get("tags"), g.get("slug")),
           "end": g.get("end")} for cid, g in G.items()}
json.dump(S, open(OUT / "gamma_slim.json", "w"), separators=(",", ":"))
print(len(S))
