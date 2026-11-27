"""Probe 2026-11-27 (director): is a token-unlock calendar reachable keyless from a runner? Field names only."""
import json
import urllib.error

from lab import common as c

c.set_rate("api.llama.fi", 0.5)   # DefiLlama free API: no per-route limit published for these; one request each


def show(name, url):
    try:
        x = c.get(url)
        if isinstance(x, list):
            print(f"--- {name}: OK list of {len(x)}; first keys {sorted(x[0].keys()) if x and isinstance(x[0], dict) else type(x[0]).__name__ if x else '-'}")
            if x and isinstance(x[0], dict):
                print(json.dumps(x[0])[:700])
        elif isinstance(x, dict):
            print(f"--- {name}: OK dict keys {list(x.keys())[:25]}")
            print(json.dumps(x)[:700])
        return x
    except urllib.error.HTTPError as e:
        print(f"--- {name}: HTTP {e.code}")
    except Exception as e:  # noqa: BLE001
        print(f"--- {name}: {e!r}"[:300])
    return None


lst = show("emissions list", "https://api.llama.fi/emissions")
if isinstance(lst, list) and lst and isinstance(lst[0], dict):
    slug = lst[0].get("token") or lst[0].get("name") or lst[0].get("protocolId")
    print("first slug:", slug)
show("emission arbitrum", "https://api.llama.fi/emission/arbitrum")
