"""Unit tests for lab/books.py (reader, chunk format) and lab/bookpull.py (puller) on synthetic data, no network.

Run from the repo root:
    .venv/bin/python -I -m unittest discover -s lab/tests -p "test_books.py"
"""
from __future__ import annotations

import copy
import gzip
import json
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script dir; we need `lab`
from lab import bookpull, books  # noqa: E402

SET = "pm-updown"
D0 = 1796083200            # 2026-12-01T00:00:00Z
KEY = "test-key-not-a-secret"


def make_snaps(start: int, n: int, seed: int = 1, n_markets: int = 6, step: int = 300) -> list[dict]:
    """n snapshots one step apart (a few seconds of jitter): markets come and go, books change sometimes."""
    rng = random.Random(seed)
    state = {m: [m, start * 1000, [[0.5, 10.0]], [[0.52, 5.0]], 0.5] for m in range(100, 100 + n_markets)}
    out = []
    for k in range(n):
        ts = start + k * step + rng.randint(0, 5)
        present = sorted(m for m in state if rng.random() < 0.85) or [100]
        for m in present:
            if rng.random() < 0.4:
                p = round(rng.uniform(0.02, 0.97), 2)
                state[m] = [m, ts * 1000 - rng.randint(0, 999), [[p, round(rng.uniform(1, 500), 2)], [round(p - 0.01, 2), 7.5]],
                            [[round(p + 0.01, 2), 3.0]], rng.choice([None, p, 0.33])]
        out.append({"ts": ts, "rows": copy.deepcopy([state[m] for m in present])})
    return out


def market(mid: int) -> dict:
    return {"id": mid, "condition_id": f"0x{mid:064x}", "up_token": str(10 ** 70 + mid), "down_token": str(2 * 10 ** 70 + mid),
            "ticker": "TST", "title": f"Test (TST) Up or Down on December {mid % 28 + 1}?", "end_ts": D0 + 3 * 86400,
            "end_date": "2026-12-04T21:00:00Z", "created_at": "2026-12-01T13:00:00Z",
            "fee_schedule": {"feesEnabled": True, "feeSchedule": {"rate": 0.05}}, "first_seen": D0, "last_seen": D0}


class FakeWorker:
    """Stands in for bookpull._get: answers /export, /markets and /stats from lists in memory."""

    def __init__(self, snaps: list[dict], markets: list[dict] | None = None):
        self.snaps, self.hidden, self.calls = snaps, set(), []
        self.markets = markets if markets is not None else [market(m) for m in range(100, 120)]
        self.fail_after: int | None = None

    def visible(self):
        return [s for s in self.snaps if s["ts"] not in self.hidden]

    def __call__(self, base, path, params, key):
        assert key == KEY, "the puller must send the key from env"
        self.calls.append((path, dict(params)))
        if self.fail_after is not None and len(self.calls) > self.fail_after:
            raise bookpull.Transient("HTTP 503 from /export: synthetic outage")
        if path == "/export":
            after, limit = int(params["after"]), int(params["limit"])
            rows = [s for s in self.visible() if s["ts"] > after][:limit]
            return json.loads(json.dumps({"set": params["set"], "next_after": rows[-1]["ts"] if len(rows) == limit else None,
                                          "snaps": [{"ts": s["ts"], "n": len(s["rows"]), "rows": s["rows"]} for s in rows]}))
        if path == "/markets":
            since = int(params["since_id"])
            return {"set": params["set"], "markets": copy.deepcopy([m for m in self.markets if m["id"] > since]),
                    "next_since_id": None}
        if path == "/stats":
            days: dict[str, dict] = {}
            for s in self.visible():
                d = days.setdefault(books.day_of(s["ts"]), {"snaps": 0, "errors": 0})
                d["snaps"] += 1
            return {"set": params["set"], "days": [{"day": k, **v} for k, v in sorted(days.items())]}
        raise AssertionError(f"unexpected path {path}")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.data = root / "lab" / "bookdata"
        self.cfg = root / "lab" / "bookrec.json"
        self.cfg.parent.mkdir(parents=True)
        self.cfg.write_text(json.dumps({"base_url": "https://bookrec.example.workers.dev", "sets": [SET],
                                        "target_coverage": 0.95, "step_s": 300, "page_limit": 7,
                                        "max_pages_per_run": 500, "max_seconds_per_run": 60}))
        for p in (mock.patch.object(books, "DATA", self.data), mock.patch.object(bookpull, "CONFIG", self.cfg),
                  mock.patch.dict(os.environ, {bookpull.KEY_ENV: KEY})):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def files(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.data)): p.read_bytes() for p in sorted(self.data.rglob("*")) if p.is_file()}

    def chunk_files(self) -> dict[str, bytes]:
        return {k: v for k, v in self.files().items() if k.endswith(".jsonl.gz")}

    def stored(self) -> list[dict]:
        return list(books.raw(SET, None, None))


class TestChunkFormat(Base):
    def test_delta_round_trip_is_exact(self):
        snaps = make_snaps(D0, 250, seed=7)
        data = books.encode(snaps)
        self.assertEqual(books.decode(data), snaps)
        lines = [json.loads(x) for x in gzip.decompress(data).decode().splitlines()]
        self.assertEqual(len(lines[0]["rows"]), len(snaps[0]["rows"]), "the first line is full")
        self.assertLess(sum(len(x["rows"]) for x in lines), sum(len(s["rows"]) for s in snaps), "later lines are deltas")

    def test_market_that_leaves_and_returns(self):
        a, b = [1, 10, [[0.4, 5]], [[0.6, 5]], None], [1, 20, [[0.3, 5]], [[0.7, 5]], 0.3]
        other = [2, 11, [], [[0.9, 1]], 0.9]
        snaps = [{"ts": D0, "rows": [a, other]}, {"ts": D0 + 300, "rows": [other]},
                 {"ts": D0 + 600, "rows": [a, other]}, {"ts": D0 + 900, "rows": [b]}, {"ts": D0 + 1200, "rows": []}]
        self.assertEqual(books.decode(books.encode(snaps)), snaps)

    def test_encode_is_deterministic_and_rejects_disorder(self):
        snaps = make_snaps(D0, 20)
        self.assertEqual(books.encode(snaps), books.encode(copy.deepcopy(snaps)))
        with self.assertRaises(ValueError):
            books.encode([snaps[1], snaps[0]])


class TestPull(Base):
    def test_idempotent_re_pull(self):
        w = FakeWorker(make_snaps(D0 + 3600, 60))
        with mock.patch.object(bookpull, "_get", w):
            r1 = bookpull.pull()
            self.assertTrue(r1["ok"], r1)
            self.assertEqual(r1["new_snapshots"], 60)
            before = self.files()
            r2 = bookpull.pull()
        self.assertTrue(r2["ok"], r2)
        self.assertEqual(r2["new_snapshots"], 0)
        after = self.files()
        self.assertEqual({k: v for k, v in after.items() if k != "status.json"},
                         {k: v for k, v in before.items() if k != "status.json"}, "a second run writes no data")
        self.assertEqual(self.stored(), w.snaps)
        self.assertEqual(bookpull.status()["sets"][SET]["cursor"], w.snaps[-1]["ts"])
        self.assertEqual(len(books.markets(SET)), 20)

    def test_new_snapshots_append_a_chunk_and_rebuild_exactly(self):
        snaps = make_snaps(D0 + 3600, 90, seed=3)
        w = FakeWorker(snaps[:50])
        with mock.patch.object(bookpull, "_get", w):
            bookpull.pull()
            first = self.chunk_files()
            w.snaps = snaps
            r = bookpull.pull()
        self.assertEqual(r["new_snapshots"], 40)
        now = self.chunk_files()
        self.assertTrue(set(first) < set(now))
        self.assertTrue(all(now[k] == v for k, v in first.items()), "chunks are never rewritten")
        self.assertEqual(self.stored(), snaps)
        got = list(books.snapshots(SET))
        self.assertEqual(got[17]["ts"], books.iso(snaps[17]["ts"]))
        self.assertEqual(got[17]["books"], {r[0]: {"book_ts": r[1], "bids": r[2], "asks": r[3], "last": r[4]}
                                            for r in snaps[17]["rows"]})

    def test_day_boundary_split(self):
        snaps = make_snaps(D0 + 86400 - 1800, 12)          # 23:30 .. 00:25
        w = FakeWorker(snaps)
        with mock.patch.object(bookpull, "_get", w):
            bookpull.pull()
        chunks = self.chunk_files()
        days = sorted({k.split("/")[1] for k in chunks})
        self.assertEqual(days, ["2026-12-01", "2026-12-02"])
        for name, data in chunks.items():
            day = name.split("/")[1]
            lines = [json.loads(x) for x in gzip.decompress(data).decode().splitlines()]
            self.assertTrue(all(books.day_of(x["ts"]) == day for x in lines))
            self.assertEqual(len(lines[0]["rows"]), len(lines[0]["ids"]), "each chunk starts full")
        self.assertEqual(self.stored(), snaps)

    def test_failure_mid_run_keeps_what_was_fetched_and_never_raises(self):
        snaps = make_snaps(D0 + 3600, 40)
        w = FakeWorker(snaps)
        w.fail_after = 3                                   # page_limit 7: 21 snapshots arrive, then 503s
        with mock.patch.object(bookpull, "_get", w):
            r = bookpull.pull()
            self.assertFalse(r["ok"])
            self.assertIn("503", r["error"])
            self.assertEqual(r["new_snapshots"], 21)
            (self.data / SET / "2026-12-01" / "123-456.jsonl.gz.tmp").write_bytes(b"junk")   # as a crash would leave
            w.fail_after = None
            r = bookpull.pull()
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["new_snapshots"], 19)
        self.assertEqual(self.stored(), snaps)
        self.assertFalse(list(self.data.rglob("*.tmp")))

    def test_skips_without_key_or_config_and_reports_bad_config(self):
        with mock.patch.dict(os.environ, {bookpull.KEY_ENV: ""}):
            r = bookpull.pull()
        self.assertTrue(r["ok"])
        self.assertIn("BOOKREC_KEY is not set", r["skipped"])   # tick.py warns on this exact text
        self.cfg.write_text("{not json")
        r = bookpull.pull()
        self.assertFalse(r["ok"])
        self.assertIn("not valid JSON", r["error"])
        self.cfg.unlink()
        r = bookpull.pull()
        self.assertTrue(r["ok"])
        self.assertIn("missing", r["skipped"])

    def test_config_validation_names_bad_fields(self):
        self.cfg.write_text(json.dumps({"base_url": "http://x/", "sets": [], "target_coverage": 2, "step_s": 7}))
        with self.assertRaises(bookpull.ConfigError) as e:
            bookpull.load_config()
        for field in ("base_url", "sets", "target_coverage", "step_s"):
            self.assertIn(field, str(e.exception))

    def test_reconcile_fills_a_gap_and_reports_extra(self):
        snaps = make_snaps(D0 + 3600, 30)
        w = FakeWorker(snaps)
        w.hidden = {snaps[10]["ts"], snaps[11]["ts"]}       # not visible at pull time (an export race)
        with mock.patch.object(bookpull, "_get", w):
            bookpull.pull()
            self.assertEqual(len(self.stored()), 28)
            w.hidden = set()
            rep = bookpull.reconcile(days=31)
            self.assertTrue(rep["ok"], rep)
            row = rep["sets"][SET][0]
            self.assertEqual((row["worker"], row["repo"], row["fetched"], row["action"]), (30, 28, 2, "fetched"))
            self.assertEqual(self.stored(), snaps)
            rep = bookpull.reconcile(days=31)
            self.assertEqual(rep["sets"][SET][0]["action"], "ok")
            w.hidden = {snaps[3]["ts"]}                     # the Worker lost one the repo has
            rep = bookpull.reconcile(days=31)
        self.assertFalse(rep["ok"])
        self.assertTrue(rep["sets"][SET][0]["action"].startswith("anomaly"))
        self.assertEqual(self.stored(), snaps, "nothing is deleted")


class TestReader(Base):
    def write(self, snaps):
        w = FakeWorker(snaps)
        with mock.patch.object(bookpull, "_get", w):
            r = bookpull.pull()
        self.assertTrue(r["ok"], r)

    def test_coverage_math(self):
        t0 = D0 + 7200
        snaps = [{"ts": t0 + k * 300 + 2, "rows": [[100, 1, [], [], None]]} for k in range(12) if k not in (3, 4, 9)]
        self.write(snaps)
        self.assertAlmostEqual(books.coverage(SET, t0, t0 + 3600), 9 / 12)
        self.assertAlmostEqual(books.coverage(SET, t0 + 150, t0 + 3600), 8 / 11)   # slots start at t0+300 .. t0+3300
        self.assertEqual(books.slots_present(SET, t0 - 3600, t0 + 3600), (9, 24))
        self.assertEqual(books.coverage(SET, t0, t0), 0.0)
        self.assertAlmostEqual(books.coverage(SET, books.iso(t0), books.iso(t0 + 3600)), 0.75)

    def test_coverage_24h_of_a_young_record_starts_at_its_first_snapshot(self):
        self.assertEqual(bookpull._coverage_24h(SET, 300, D0 + 86400), 0.0)          # nothing stored
        t0 = D0 + 6 * 3600                                                            # recording starts 06:00
        self.write([{"ts": t0 + k * 300 + 3, "rows": [[100, 1, [], [], None]]} for k in range(24) if k != 5])
        now = t0 + 2 * 3600 + 100                                                     # 08:01:40, slots 06:00-07:55
        self.assertAlmostEqual(bookpull._coverage_24h(SET, 300, now), 23 / 24, places=4)
        self.assertAlmostEqual(bookpull._coverage_24h(SET, 300, t0 + 86400 + 100), 23 / 288, places=4)   # full 24 h
        self.assertEqual(bookpull._coverage_24h(SET, 300, t0 + 200), 1.0)          # only the open slot so far

    def test_as_of_respects_age_limit_and_never_looks_ahead(self):
        t0 = D0 + 7200
        self.write([{"ts": t0, "rows": [[100, 1, [[0.4, 1]], [], None]]},
                    {"ts": t0 + 900, "rows": [[100, 2, [[0.5, 1]], [], None]]}])
        self.assertIsNone(books.as_of(SET, t0 - 1))
        self.assertEqual(books.as_of(SET, t0)["ts"], books.iso(t0))
        self.assertEqual(books.as_of(SET, t0 + 600)["books"][100]["bids"], [[0.4, 1]])
        self.assertIsNone(books.as_of(SET, t0 + 601))
        self.assertEqual(books.as_of(SET, t0 + 899, max_age_s=900)["ts"], books.iso(t0))
        self.assertEqual(books.as_of(SET, books.iso(t0 + 900))["books"][100]["book_ts"], 2)

    def test_snapshots_window(self):
        snaps = make_snaps(D0 + 600, 20)
        self.write(snaps)
        got = list(books.snapshots(SET, snaps[5]["ts"], snaps[9]["ts"]))
        self.assertEqual([g["ts"] for g in got], [books.iso(s["ts"]) for s in snaps[5:10]])


if __name__ == "__main__":
    unittest.main()
