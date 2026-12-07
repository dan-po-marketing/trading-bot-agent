"""Notes: check the scan's files (counts only, no headline printed): every day file decompresses fully, every status
file lists 96 batches, each answered or missing.
    --run screens 2026-12-07-notes-news-shock-source/verify.py 20260617 20261204
"""
import gzip
import json
import sys
from collections import Counter
from datetime import datetime, timedelta

from lab import common as c

OUT = c.ROOT / "logs" / "news-shock" / "gkg"
d0, d1 = (datetime.strptime(x, "%Y%m%d") for x in sys.argv[1:3])
bad, rows, st_count, arts = [], 0, Counter(), 0
flags = Counter()
for k in range((d1 - d0).days + 1):
    d = (d0 + timedelta(days=k)).strftime("%Y%m%d")
    try:
        st = json.loads((OUT / f"{d}.status.json").read_text())
        if len(st) != 96:
            bad.append((d, f"{len(st)} batches"))
        for v in st.values():
            st_count[v["status"]] += 1
            arts += v["articles"]
        with gzip.open(OUT / f"{d}.jsonl.gz", "rt") as g:
            for line in g:
                a = json.loads(line)
                rows += 1
                flags[(a["crypto"], a["market"])] += 1
    except Exception as e:
        bad.append((d, repr(e)[:120]))
out = {"days": (d1 - d0).days + 1, "bad_days": bad, "batch_status": dict(st_count), "articles_seen": arts,
       "rows_kept": rows, "kept_by_universe_terms": {f"crypto={k[0]},market={k[1]}": v for k, v in flags.items()}}
c.write_json(c.ROOT / "screens/2026-12-07-notes-news-shock-source/work/scan_check.json", out)
print(json.dumps(out, indent=1))
sys.exit(1 if bad else 0)
