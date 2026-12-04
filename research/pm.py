"""Shared helpers for the 2026-11-18 free checks: validated config, rate-capped Polymarket HTTP with retries, ntfy."""
from __future__ import annotations

import gzip
import http.client
import json
import os
import re
import ssl
import threading
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import get_type_hints

import certifi
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
RESULTS = HERE / "results"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
CTX = ssl.create_default_context(cafile=certifi.where())  # python.org Python ships without CA certs (ntfy.md #7)
HEADERS = {"User-Agent": "trading-bot-research/1", "Accept-Encoding": "gzip"}  # /events over 50 rows needs gzip

# Polymarket's published per-IP limits (docs; ~/agent-hub/platforms/polymarket.md #7): Gamma 4,000 req/10 s overall,
# /markets 300/10 s, /events 500/10 s; CLOB /book 1,500/10 s, /prices-history 1,000/10 s. 90% of the tightest route
# would be 27 req/s on Gamma and 90 req/s on CLOB, but Gamma answered 429 at about 16 req/s from two processes on
# 2026-11-17 (polymarket.md #18), so Gamma is capped at 4 req/s per process and CLOB at 40% of its limit.
RATE_PER_S = {"gamma": 4.0, "clob": 40.0}


@dataclass(frozen=True)
class Favourites:
    min_volume_usd: float
    dev_from: str
    holdout_from: str
    holdout_to: str
    horizons_days: list
    primary_horizon_days: int
    primary_category: str
    fav_min: float
    fav_max: float
    stale_hours: float
    cost_primary: float
    cost_stress: float
    min_dev_mean: float
    min_dev_t: float
    min_holdout_t: float
    placebo_max_t: float
    secondary_cells: int
    bank_usd: float
    stake_usd: float
    target_monthly: float
    workers: int
    categories: dict


@dataclass(frozen=True)
class Arb:
    label: str
    scan_interval_s: int
    window_days: float
    max_gap_minutes: float
    min_stake_usd: float
    max_stake_usd: float
    report_stake_usd: float
    min_profit_usd: float
    settle_days: float
    min_monthly_return: float
    bank_usd: float
    screen_tolerance: float
    retake_hours: float


@dataclass(frozen=True)
class Ntfy:
    topic_file: str


@dataclass(frozen=True)
class Config:
    favourites: Favourites
    arb: Arb
    ntfy: Ntfy


def ts(s: str | None) -> float | None:
    """Epoch seconds from Polymarket's mixed timestamp formats ('2026-06-30T00:00:00Z', '2026-01-01 12:18:33+00')."""
    if not s:
        return None
    s = s.strip().replace(" ", "T")
    if re.search(r"[+-]\d\d$", s):
        s += ":00"
    d = datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def iso(t: float | None) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if t else "-"


def _build(cls, raw: dict, where: str):
    hints = get_type_hints(cls)
    names = {f.name for f in fields(cls)}
    missing, unknown = sorted(names - set(raw)), sorted(set(raw) - names)
    if missing or unknown:
        raise SystemExit(f"config.toml [{where}]: missing {missing}, unknown {unknown}")
    out = {}
    for f in fields(cls):
        v, t = raw[f.name], hints[f.name]
        if t is float and isinstance(v, int) and not isinstance(v, bool):
            v = float(v)
        if not isinstance(v, t) or isinstance(v, bool):
            raise SystemExit(f"config.toml [{where}] {f.name}: expected {t.__name__}, got {v!r}")
        out[f.name] = v
    return cls(**out)


def load_config(path: Path = HERE / "config.toml") -> Config:
    """Parse and validate every parameter before any request is made (fails fast with the reason)."""
    try:
        raw = tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise SystemExit(f"config.toml unreadable: {e}")
    for section in ("favourites", "arb", "ntfy"):
        if not isinstance(raw.get(section), dict):
            raise SystemExit(f"config.toml: missing section [{section}]")
    cfg = Config(_build(Favourites, raw["favourites"], "favourites"), _build(Arb, raw["arb"], "arb"),
                 _build(Ntfy, raw["ntfy"], "ntfy"))
    f, a = cfg.favourites, cfg.arb
    try:
        bounds = [ts(f.dev_from), ts(f.holdout_from), ts(f.holdout_to)]
    except ValueError as e:
        raise SystemExit(f"config.toml [favourites]: bad date ({e})")
    if not bounds[0] < bounds[1] < bounds[2]:
        raise SystemExit("config.toml [favourites]: need dev_from < holdout_from < holdout_to")
    if not 0.5 <= f.fav_min < f.fav_max < 1:
        raise SystemExit("config.toml [favourites]: need 0.5 <= fav_min < fav_max < 1")
    if not all(isinstance(h, int) and h > 0 for h in f.horizons_days) or f.primary_horizon_days not in f.horizons_days:
        raise SystemExit("config.toml [favourites]: horizons_days must be positive ints that include primary_horizon_days")
    if not all(isinstance(v, list) and all(isinstance(s, str) for s in v) for v in f.categories.values()):
        raise SystemExit("config.toml [favourites.categories]: each category is a list of tag slugs")
    if f.primary_category not in {*f.categories, "other", "all"}:
        raise SystemExit(f"config.toml [favourites]: unknown primary_category {f.primary_category!r}")
    if not 0 < f.cost_primary < f.cost_stress < 0.1 or f.workers < 1 or f.stake_usd > f.bank_usd:
        raise SystemExit("config.toml [favourites]: need 0 < cost_primary < cost_stress < 0.1, workers >= 1, stake <= bank")
    if not 0 < a.min_stake_usd <= a.report_stake_usd <= a.max_stake_usd <= a.bank_usd or a.scan_interval_s < 60:
        raise SystemExit("config.toml [arb]: need 0 < min_stake <= report_stake <= max_stake <= bank, interval >= 60 s")
    if not re.fullmatch(r"[A-Za-z0-9.\-]+", a.label):
        raise SystemExit(f"config.toml [arb]: label {a.label!r} must be a plain launchd label")
    return cfg


def topic(cfg: Config) -> str:
    """The ntfy topic (a secret: anyone who knows it can read the pushes). Env NTFY_TOPIC wins over the local file."""
    if os.environ.get("NTFY_TOPIC"):
        return os.environ["NTFY_TOPIC"]
    path = (HERE / cfg.ntfy.topic_file).resolve()
    try:
        return json.loads(path.read_text())["ntfy_topic"]
    except (OSError, KeyError, json.JSONDecodeError) as e:
        raise SystemExit(f"no ntfy topic: set NTFY_TOPIC or put {{\"ntfy_topic\": ...}} in {path} ({e!r})")


class Transient(Exception):
    """HTTP 429, 5xx or a network failure: worth retrying. Other HTTP errors surface at once."""


class Limiter:
    def __init__(self, per_s: float):
        self.gap, self.lock, self.next = 1.0 / per_s, threading.Lock(), 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            at = max(now, self.next)
            self.next = at + self.gap
        time.sleep(max(0.0, at - now))


LIMITS = {k: Limiter(v) for k, v in RATE_PER_S.items()}


@retry(retry=retry_if_exception_type(Transient), stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=5, min=2, max=30), reraise=True)   # 5 s, then 10 s: outlasts a 10 s window
def _send(req: urllib.request.Request, limiter: Limiter | None) -> bytes:
    if limiter:
        limiter.wait()
    try:
        with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
            raw = r.read()
            return gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw
    except urllib.error.HTTPError as e:
        if e.code == 429 or e.code >= 500:
            raise Transient(f"HTTP {e.code} from {req.full_url}") from e
        raise
    except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
        raise Transient(f"{e!r} from {req.full_url}") from e


def _limiter(url: str) -> Limiter:
    return LIMITS["gamma" if url.startswith(GAMMA) else "clob"]


def get(url: str, **params):
    q = f"{url}?{urllib.parse.urlencode(params)}" if params else url
    return json.loads(_send(urllib.request.Request(q, headers=HEADERS), _limiter(url)))


def post(url: str, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={**HEADERS, "Content-Type": "application/json"})
    return json.loads(_send(req, _limiter(url)))


def ntfy(cfg: Config, title: str, body: str, prio: int = 3, dry_run: bool = False) -> None:
    """Push to Daniel's phone. ASCII title (ntfy.md #4), body trimmed to 3,500 bytes (#3), 4 = warning (#6)."""
    title = title.encode("ascii", "replace").decode()
    data = body.encode()[:3500]
    if dry_run:
        print(f"[dry-run] ntfy, priority {prio}: {title}\n{data.decode(errors='ignore')}")
        return
    req = urllib.request.Request(f"https://ntfy.sh/{topic(cfg)}", data=data, method="POST",
                                 headers={"Title": title, "Priority": str(prio)})
    _send(req, None)
