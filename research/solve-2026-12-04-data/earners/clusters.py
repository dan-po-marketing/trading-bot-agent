"""Cluster rules, fixed before the held-up wallets were looked at. Applied in this order; the first match wins."""

RULES = [
    ("maker", "Rests orders: >= 60% of its dollar volume filled as maker",
     lambda f: (f.get("maker_share") or 0) >= 0.60),
    ("favourites", "Buys at >= 90c and holds: >= 60% of buy dollars at >= 0.90 and sells < 25% of buy dollars",
     lambda f: (f["bands"].get("0.90-0.97", 0) + f["bands"].get(">=0.97", 0)) >= 0.60 and f["sell_to_buy"] < 0.25),
    ("crypto", "Crypto price markets: >= 50% of dollar volume in crypto-tagged markets (up/down, ladders, targets)",
     lambda f: f["cats"].get("crypto", 0) >= 0.50),
    ("weather", "Weather markets: >= 50% of dollar volume", lambda f: f["cats"].get("weather", 0) >= 0.50),
    ("sports", "Sports bettor: >= 50% of dollar volume in sports markets", lambda f: f["cats"].get("sports", 0) >= 0.50),
    ("politics", "Politics/geopolitics: >= 50% of dollar volume", lambda f: f["cats"].get("politics", 0) >= 0.50),
    ("longshots", "Long shots: >= 40% of buy dollars under 10c", lambda f: f["bands"].get("<0.10", 0) >= 0.40),
    ("in-and-out", "Trades in and out: sells >= 60% of what it buys", lambda f: f["sell_to_buy"] >= 0.60),
    ("mixed", "None of the above", lambda f: True),
]


def assign(f):
    for name, _, rule in RULES:
        if rule(f):
            return name
    return "mixed"
