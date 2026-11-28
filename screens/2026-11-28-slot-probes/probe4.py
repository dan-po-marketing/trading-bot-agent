"""Probe 4 (director, 2026-11-28 slot-free run): the scale of the two prediction-market venues inside Binance Wallet
(Predict.fun since 2026-04, Event Rush on 42.space since 2026-05), from DefiLlama's keyless protocol list. Prints
names, categories, chains and TVL only; for comparison, Polymarket's own entries.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-11-28-slot-probes/probe4.py
"""
from __future__ import annotations

from lab import common as c

# DefiLlama's free API publishes no hard limit for these routes; two requests in all.
c.set_rate("api.llama.fi", 0.5)

ps = c.get("https://api.llama.fi/protocols")
print("protocols:", len(ps))
keys = ("predict", "42", "polymarket", "opinion", "limitless", "myriad", "kalshi")
for p in ps:
    name = (p.get("name") or "").lower()
    slug = (p.get("slug") or "").lower()
    cat = (p.get("category") or "")
    if any(k in name or k in slug for k in keys) and (cat.lower().startswith("prediction") or "predict" in name
                                                         or "42" in slug or "polymarket" in name):
        print(f"{p.get('name')!r:32s} slug={p.get('slug')!r:28s} cat={cat!r:22s} "
              f"chains={(p.get('chains') or [])[:4]} tvl=${(p.get('tvl') or 0)/1e6:.2f}M")
cats = sorted({(p.get("category") or "") for p in ps if "predict" in (p.get("category") or "").lower()})
print("prediction categories:", cats)
top = sorted((p for p in ps if (p.get("category") or "").lower().startswith("prediction")),
             key=lambda p: -(p.get("tvl") or 0))[:15]
for p in top:
    print(f"TOP {p.get('name')!r:32s} chains={(p.get('chains') or [])[:3]} tvl=${(p.get('tvl') or 0)/1e6:.1f}M")
