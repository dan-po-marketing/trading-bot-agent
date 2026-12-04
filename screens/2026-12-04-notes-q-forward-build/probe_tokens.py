"""Notes (2026-12-04, director): before E6 is registered, check the shape of Polymarket's CLOB market record for the
daily "Up or Down" markets, so E6's result reader (exp.py payout_side) matches it. Prints only the token outcome
names, whether a winner flag field exists, and the market's closed / accepting_orders flags, for markets that are
still OPEN (their target day is at least 2 days ahead). No price, no winner, no book, no outcome is printed or read
into any decision. Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-04-notes-q-forward-build/probe_tokens.py
"""
import time

from lab import books
from lab import common as c

CLOB = "https://clob.polymarket.com"


def main() -> None:
    meta = books.markets("pm-updown")
    soon = time.time() + 2 * 86400
    open_ = sorted(((m["end_ts"], mid, m) for mid, m in meta.items() if m.get("end_ts") and m["end_ts"] > soon
                    and m.get("condition_id")), key=lambda x: (x[0], x[1]))[:3]
    print(f"{len(meta)} markets in the list; checking {len(open_)} open ones")
    for end_ts, mid, m in open_:
        cm = c.get(f"{CLOB}/markets/{m['condition_id']}")
        toks = cm.get("tokens") or []
        print({"market": mid, "ticker": m.get("ticker"), "end": books.iso(int(end_ts)),
               "closed": cm.get("closed"), "accepting_orders": cm.get("accepting_orders"),
               "outcomes": [t.get("outcome") for t in toks], "winner_field": all("winner" in t for t in toks),
               "token_ids_match": sorted(str(t.get("token_id")) for t in toks)
               == sorted([str(m.get("up_token")), str(m.get("down_token"))])})


if __name__ == "__main__":
    main()
