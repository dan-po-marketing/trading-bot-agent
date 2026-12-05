"""Pull the game recorder lab-gamerec (cloud/gamerec/) into lab/gamedata/.

    python3 -m lab.gamepull            # needs env GAMEREC_KEY

Writes lab/gamedata/<YYYY-MM-DD>.jsonl.gz (one snapshot a line, by the UTC day of its slot, as the Worker's /export
returns it), lab/gamedata/games.json (every game, by id) and lab/gamedata/status.json ({"last_ts": ...}).
Appends only: a day file is rewritten with its old lines plus the new ones. Never raises on a network failure: it
prints {"skipped": reason} and exits 0, so a caller's run survives it.
Until GAMEREC_KEY is a GitHub secret, the lead's cloud session runs this and pushes the result.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://lab-gamerec.daniel-polozhy.workers.dev"
OUT = Path(__file__).resolve().parent / "gamedata"
MAX_PAGES = 60          # 300 snapshots a page: 12.5 days of minutes a run


def _get(path: str, key: str) -> dict:
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + key, "User-Agent": "lab-gamepull/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def _read_day(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with gzip.open(p, "rt") as f:
        return [json.loads(x) for x in f if x.strip()]


def pull() -> dict:
    key = os.environ.get("GAMEREC_KEY", "").strip()
    if not key:
        return {"skipped": "GAMEREC_KEY is not set"}
    OUT.mkdir(exist_ok=True)
    st_p = OUT / "status.json"
    last = json.loads(st_p.read_text())["last_ts"] if st_p.exists() else 0
    new: dict[str, list[dict]] = {}
    n = 0
    try:
        for _ in range(MAX_PAGES):
            d = _get(f"/export?since_ts={last}&limit=300", key)
            for s in d["snaps"]:
                new.setdefault(time.strftime("%Y-%m-%d", time.gmtime(s["slot"])), []).append(s)
                last = max(last, s["ts"])
                n += 1
            if not d["next_since_ts"]:
                break
        games, after = {}, 0
        while True:
            d = _get(f"/games?after_id={after}", key)
            for g in d["games"]:
                games[str(g["id"])] = g
            if not d["next_after_id"]:
                break
            after = d["next_after_id"]
    except Exception as ex:  # noqa: BLE001
        return {"skipped": f"{type(ex).__name__}: {ex}"[:200]}
    for day, snaps in new.items():
        p = OUT / f"{day}.jsonl.gz"
        have = {s["ts"]: s for s in _read_day(p)}
        have.update({s["ts"]: s for s in snaps})
        tmp = p.with_suffix(".tmp")
        with gzip.open(tmp, "wt") as f:
            for ts in sorted(have):
                f.write(json.dumps(have[ts], separators=(",", ":")) + "\n")
        tmp.replace(p)
    g_p = OUT / "games.json"
    known = json.loads(g_p.read_text()) if g_p.exists() else {}
    known.update(games)
    g_p.write_text(json.dumps(known, separators=(",", ":"), sort_keys=True))
    st_p.write_text(json.dumps({"last_ts": last, "pulled_at": int(time.time())}))
    return {"snaps": n, "days": sorted(new), "games": len(known), "last_ts": last}


if __name__ == "__main__":
    print(json.dumps(pull()))
    sys.exit(0)
