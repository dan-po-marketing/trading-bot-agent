"""Tests for lab/screens.py and its wiring in lab/tick.py. Every test works in a temporary folder (a temporary git repo
where commits matter); nothing touches the real lab.

    .venv/bin/python -I -m unittest discover -s lab/tests -p "test_screens.py"     # from the repo root
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))   # -I drops the script dir and the cwd; we need `lab`
from lab import screens as sc  # noqa: E402
from lab import tick  # noqa: E402

BAR = math.sqrt(2 * math.log(29))          # S = 29: 2.5951
BAR31 = math.sqrt(2 * math.log(31))        # S = 31: 2.6207
NEW, OLD = "2026-12-02-demo", "2026-11-30-old"
PROTOCOL = """# Screen 29: demo
## Mechanism
Who pays.
## Data
Sources.
## Rules
Exactly what.
## Costs
Fees.
## Control
Cash.
## Statistics and bar
Gates in gates.json.
## Units and power
Enough units.
"""
GATES = {"kind": "screen", "unit": "target date", "runs": ["screen.py"],
         "void": [{"metric": "units", "op": "<", "value": 40}],
         "pass": [{"name": "luck", "metric": "t", "op": ">=", "value": 2.6},
                  {"name": "stress", "metric": "stress_pct_month", "op": ">", "value": 0},
                  {"name": "money", "metric": "pct_month", "op": ">=", "value": 5.0},
                  {"name": "one_bet", "metric": "pct_month_without_best", "op": ">=", "value": 2.5}]}
# A screen script for the CLI tests: writes results.json from env SCREEN_METRICS (JSON), unless given --skip.
SCRIPT = """import json, os, sys
from pathlib import Path
m = json.loads(os.environ.get("SCREEN_METRICS", "{}"))
if "--skip" not in sys.argv:
    (Path(__file__).parent / "results.json").write_text(json.dumps({"metrics": m, "argv": sys.argv[1:]}))
print("ran", sys.argv[1:])
"""
GOOD = {"units": 100, "t": 2.71, "stress_pct_month": 1.0, "pct_month": 6.0, "pct_month_without_best": 3.0}
ENV_KEYS = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")
_saved: dict = {}


def setUpModule() -> None:   # the user's global git config (hooks, signing) must not change what the tests see
    for k in ENV_KEYS:
        _saved[k] = os.environ.get(k)
    os.environ["GIT_CONFIG_GLOBAL"], os.environ["GIT_CONFIG_NOSYSTEM"] = os.devnull, "1"


def tearDownModule() -> None:
    for k, v in _saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def git(root: Path, *a: str) -> str:
    r = subprocess.run(["git", *sc.BOT, *a], cwd=root, capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(f"git {a}: {r.stderr}")
    return r.stdout


def gates(**kw) -> dict:
    g = json.loads(json.dumps(GATES))
    g.update(kw)
    return g


class Base(unittest.TestCase):
    use_git = True

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "screens").mkdir()
        (self.root / "lab" / "state").mkdir(parents=True)
        (self.root / "lab" / "state" / "usage.jsonl").write_text("")
        (self.root / "notes.txt").write_text("v1\n")
        sc._STARTED.clear()
        if self.use_git:
            git(self.root, "init", "-q", "-b", "main")
            git(self.root, "add", "-A")
            git(self.root, "commit", "-qm", "init")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def screen(self, name: str = NEW, protocol: str = PROTOCOL, gates=None, scripts=None) -> Path:
        d = self.root / "screens" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "PROTOCOL.md").write_text(protocol)
        (d / "gates.json").write_text(json.dumps(GATES if gates is None else gates, indent=1))
        for n, body in ({"screen.py": SCRIPT, "probe_cov.py": "print('coverage')\n"} if scripts is None
                        else scripts).items():
            (d / n).parent.mkdir(parents=True, exist_ok=True)
            (d / n).write_text(body)
        return d

    def old(self, scripts=None, manifest: bool = True) -> Path:
        """A past screen folder, committed, and the replay manifest written from it."""
        d = self.root / "screens" / OLD
        for n, body in (scripts or {"screen.py": "print('old')\n", "work/dl.py": "print(1)\n"}).items():
            (d / n).parent.mkdir(parents=True, exist_ok=True)
            (d / n).write_text(body)
        if self.use_git:
            git(self.root, "add", "-A")
            git(self.root, "commit", "-qm", "old screen")
        if manifest:
            sc.c.write_json(self.root / sc.OLD_MANIFEST, sc.old_manifest(self.root))
        return d

    def freeze(self, name: str = NEW, fix: str | None = None) -> dict:
        return sc.freeze(self.root, name, s=29, bar_t=BAR, fix=fix)

    def ledger(self) -> list[dict]:
        return sc.ledger(self.root)

    def gate(self, script: str = "screen.py", name: str = NEW, args=None):
        return sc.run_gate(self.root, self.root / "screens" / name / script, args)

    def run_fake(self, metrics: dict | None, name: str = NEW, script: str = "screen.py", code: int = 0,
                 args=(), text: str | None = None) -> None:
        """What `tick.py --run screens` does: the gate, then the script (writes results.json unless metrics is None),
        then the run line."""
        d = self.root / "screens" / name
        self.gate(script, name, list(args))
        if text is not None or metrics is not None:
            (d / "results.json").write_text(text if text is not None else json.dumps({"metrics": metrics}))
        sc.log_run(self.root, name, d / script, list(args), "2026-12-02T10:00:00Z", code, 1.0)

    def refused(self, fn, *args, **kw) -> str:
        with self.assertRaises(sc.ScreenError) as cm:
            fn(*args, **kw)
        return str(cm.exception)


class Freeze(Base):
    def test_happy_path_commits_exactly_the_frozen_files_copies_and_ledger(self):
        self.screen()
        (self.root / "notes.txt").write_text("v2, dirty\n")                 # a dirty tracked file
        (self.root / "staged.txt").write_text("staged by someone\n")
        git(self.root, "add", "staged.txt")                                  # someone else's staged change
        (self.root / "screens" / NEW / "work").mkdir()
        (self.root / "screens" / NEW / "work" / "cov.json").write_text("{}")  # a download, never frozen
        res = self.freeze()
        names = ["PROTOCOL.md", "gates.json", "probe_cov.py", "screen.py"]
        files = set(git(self.root, "show", "--name-only", "--format=", "HEAD").split())
        self.assertEqual(files, {f"screens/{NEW}/{n}" for n in names} | {f"screens/{NEW}/.frozen/{n}" for n in names}
                         | {sc.LEDGER})
        subject = git(self.root, "log", "-1", "--format=%s").strip()
        self.assertTrue(subject.startswith(f"screen freeze: {NEW} "))
        self.assertEqual(git(self.root, "log", "-1", "--format=%an").strip(), "lab-bot")
        status = git(self.root, "status", "--porcelain")
        self.assertIn(" M notes.txt", status)
        self.assertIn("A  staged.txt", status)                               # still staged, not committed
        self.assertIn(f"?? screens/{NEW}/work/", status)
        self.assertIn(f" M {sc.LEDGER}", status)                             # the uncommitted "commit" line
        rows = self.ledger()
        self.assertEqual([r["action"] for r in rows], ["freeze", "commit"])
        self.assertEqual(rows[0]["subject"], subject)
        self.assertNotIn("commit", rows[0])
        self.assertEqual((rows[1]["subject"], rows[1]["sha_at_commit"]),
                         (subject, git(self.root, "rev-parse", "HEAD").strip()))
        self.assertEqual(res["commit"], rows[1]["sha_at_commit"])
        self.assertEqual((rows[0]["s"], rows[0]["bar_t"], rows[0]["kind"]), (29, round(BAR, 4), "screen"))
        self.assertEqual(sorted(rows[0]["files"]), sorted(names))
        committed = git(self.root, "show", f"HEAD:{sc.LEDGER}").splitlines()
        self.assertEqual(len(committed), 1)                                  # the freeze line, not the commit line
        for n in names:
            self.assertEqual((self.root / "screens" / NEW / ".frozen" / n).read_text(),
                             (self.root / "screens" / NEW / n).read_text())
        self.assertIn("next, in this order:", sc.freeze_report(res))

    def test_freeze_set_scope(self):
        d = self.screen(scripts={"screen.py": SCRIPT, "probe_cov.py": "", "lib/helper.py": "", "lib/deep/x.py": "",
                                 "work/dl.py": "", "fixes/old.py": "", "params.json": "{}", "tickers.csv": "a",
                                 "rules.yaml": "", "readme.txt": "", "units.json.gz": "", "hashes.jsonl": "",
                                 "work/cache.json": "{}"})
        files = self.freeze()["line"]["files"]
        self.assertEqual(sorted(files), sorted(["PROTOCOL.md", "gates.json", "params.json", "tickers.csv",
                                                "rules.yaml", "readme.txt", "screen.py", "probe_cov.py",
                                                "lib/helper.py", "lib/deep/x.py"]))
        self.assertTrue((d / ".frozen" / "lib" / "deep" / "x.py").is_file())

    def test_refuses_when_results_or_verdict_exist(self):
        for n in ("results.json", "VERDICT.json"):
            d = self.screen()
            (d / n).write_text("{}")
            self.assertIn(n, self.refused(self.freeze))
            (d / n).unlink()
        self.assertEqual(self.ledger(), [])

    def test_second_freeze_refused_and_points_to_fix(self):
        self.screen()
        self.freeze()
        self.assertIn("--fix", self.refused(self.freeze))

    def test_missing_headings_are_all_listed(self):
        self.screen(protocol="## Mechanism\n## Data\n## Rules\n## Control\n### Power\n## Database\n")
        msg = self.refused(self.freeze)
        self.assertIn("Costs, Bar, Power", msg)                              # "### Power" is not a ## heading
        self.assertEqual(self.ledger(), [])

    def test_heading_words_are_whole_words_any_case(self):
        self.assertEqual(sc.missing_headings(PROTOCOL), [])
        self.assertEqual(sc.missing_headings("## MECHANISM\n## data and rules\n## Costs\n## Controls\n## bar\n"
                                             "## Power-law\n"), ["Control"])

    def test_runs_scripts_must_exist(self):
        self.screen(scripts={"probe.py": "print(1)\n"})
        self.assertIn("screen.py does not exist", self.refused(self.freeze))

    def test_folder_rules(self):
        self.screen(name=OLD)
        self.assertIn("dated before", self.refused(self.freeze, OLD))
        self.assertIn("not a screen folder name", self.refused(self.freeze, "Demo"))
        self.assertIn("real date", self.refused(self.freeze, "2026-13-40-x"))
        self.assertIn("does not exist", self.refused(self.freeze, "2026-12-03-nothing"))
        self.screen()
        self.assertEqual(self.freeze(f"screens/{NEW}/")["line"]["folder"], NEW)

    def test_all_gate_problems_in_one_refusal(self):
        g = gates()
        g["pass"][0]["value"], g["void"][0]["value"] = 2.0, 10
        self.screen(gates=g)
        msg = self.refused(self.freeze)
        self.assertIn('"luck" "value"', msg)
        self.assertIn('"void"', msg)


class Gates(unittest.TestCase):
    def errs(self, mutate=None, bar: float = BAR, folder: Path | None = None) -> list[str]:
        g = gates()
        if mutate:
            mutate(g)
        return sc.check_gates(g, bar, folder)

    def has(self, errs: list[str], text: str) -> bool:
        return any(text in e for e in errs)

    def test_valid_and_extra_gates_allowed(self):
        self.assertEqual(self.errs(), [])
        self.assertEqual(self.errs(lambda g: g["pass"].append({"name": "beats_control", "metric": "t_control",
                                                              "op": ">=", "value": 2})), [])
        self.assertEqual(self.errs(lambda g: g["void"].append({"metric": "positions", "op": "<", "value": 100})), [])

    def test_kind_and_unit(self):
        self.assertIn('"kind"', self.errs(lambda g: g.update(kind="test"))[0])
        self.assertIn('"unit"', self.errs(lambda g: g.pop("unit"))[0])
        self.assertEqual(sc.check_gates([1], BAR), ["gates.json: the top level must be a JSON object"])

    def test_op(self):
        self.assertTrue(self.has(self.errs(lambda g: g["pass"].append(
            {"name": "x", "metric": "x", "op": "==", "value": 1})), '"op"'))

    def test_values_must_be_finite_numbers(self):
        for bad in (float("nan"), float("inf"), "5", True, None):
            e = self.errs(lambda g: g["pass"].append({"name": "x", "metric": "x", "op": ">", "value": bad}))
            self.assertTrue(self.has(e, '"value"'), bad)

    def test_metric_and_gate_names(self):
        for bad in ("T", "1x", "pct-month", "", None):
            e = self.errs(lambda g: g["pass"].append({"name": "x", "metric": bad, "op": ">", "value": 1}))
            self.assertTrue(self.has(e, '"metric"'), bad)
        self.assertTrue(self.has(self.errs(lambda g: g["pass"].append(
            {"name": "Bad Name", "metric": "x", "op": ">", "value": 1})), '"name"'))
        self.assertTrue(self.has(self.errs(lambda g: g["pass"].append({"metric": "x", "op": ">", "value": 1})),
                                 '"name"'))

    def test_gate_names_unique(self):
        self.assertTrue(self.has(self.errs(lambda g: g["pass"].append(
            {"name": "money", "metric": "pct_month", "op": ">=", "value": 6})), "unique: money"))
        self.assertTrue(self.has(self.errs(lambda g: g["void"].append(
            {"name": "luck", "metric": "positions", "op": "<", "value": 9})), "unique: luck"))

    def test_void_needs_units_floor(self):
        for mutate in (lambda g: g.update(void=[{"metric": "positions", "op": "<", "value": 100}]),
                       lambda g: g["void"][0].update(op="<="),
                       lambda g: g["void"][0].update(value=sc.MIN_VOID_UNITS - 1),
                       lambda g: g.update(void=[])):
            self.assertTrue(self.has(self.errs(mutate), '"void"'))
        self.assertEqual(self.errs(lambda g: g["void"][0].update(value=sc.MIN_VOID_UNITS)), [])

    def test_void_may_not_use_pass_or_charter_metrics(self):
        for m in ("t", "pct_month", "stress_pct_month", "pct_month_without_best"):
            e = self.errs(lambda g: g["void"].append({"metric": m, "op": "<", "value": 0}))
            self.assertTrue(self.has(e, "must never turn a FAIL into a VOID"), m)

        def extra(g):
            g["pass"].append({"name": "fills", "metric": "fill_share", "op": ">=", "value": 0.5})
            g["void"].append({"metric": "fill_share", "op": "<", "value": 0.1})
        self.assertTrue(self.has(self.errs(extra), '"void"[1] "metric"'))
        m = {"kind": "measurement", "unit": "snapshot", "runs": ["m.py"],
             "void": [{"metric": "units", "op": "<", "value": 30}, {"metric": "depth_usd", "op": "<", "value": 1}],
             "pass": [{"name": "depth", "metric": "depth_usd", "op": ">=", "value": 500}]}
        self.assertTrue(self.has(sc.check_gates(m, BAR), "must never turn a FAIL into a VOID"))

    def test_screen_needs_each_charter_gate(self):
        for name in sc.FLOORS:
            e = self.errs(lambda g: g.__setitem__("pass", [x for x in g["pass"] if x["name"] != name]))
            self.assertTrue(self.has(e, f'gate "{name}"'), name)

    def test_luck_floor_is_the_bar_with_no_slack(self):
        def luck(**kw):
            return lambda g: g["pass"][0].update(**kw)
        self.assertEqual(self.errs(luck(value=2.6)), [])
        for v in (2.595, 2.591, 2.59):                                       # all below 2.5951
            self.assertTrue(self.has(self.errs(luck(value=v)), "write 2.60"), v)
        self.assertTrue(self.has(self.errs(luck(value=2.0), bar=2.0 + 0.01), "screen bar"))
        self.assertEqual(self.errs(luck(value=2.0), bar=2.0), [])
        self.assertTrue(self.has(self.errs(luck(metric="t_stress")), '"metric"'))
        self.assertTrue(self.has(self.errs(luck(op=">")), '"op"'))

    def test_regression_luck_gate_below_the_bar_at_s31(self):
        self.assertAlmostEqual(BAR31, 2.6207, places=4)
        e = self.errs(lambda g: g["pass"][0].update(value=2.62), bar=BAR31)
        self.assertTrue(self.has(e, "write 2.63 (the bar rounded up to two decimals)"))
        self.assertEqual(self.errs(lambda g: g["pass"][0].update(value=2.63), bar=BAR31), [])
        self.assertEqual(sc.bar_up(BAR31), 2.63)
        self.assertEqual(sc.bar_up(2.0), 2.0)

    def test_other_floors_and_required_metrics(self):
        def gate(i, **kw):
            return lambda g: g["pass"][i].update(**kw)
        self.assertTrue(self.errs(gate(1, op=">=")))                         # stress must be strictly above
        self.assertTrue(self.errs(gate(1, value=-1)))
        self.assertEqual(self.errs(gate(1, value=0.5)), [])                  # stricter is fine
        self.assertTrue(self.errs(gate(2, value=4.99)))
        self.assertEqual(self.errs(gate(2, value=8)), [])
        self.assertTrue(self.errs(gate(3, value=2.4)))
        self.assertTrue(self.errs(gate(3, op=">")))
        for i, name in ((1, "stress"), (2, "money"), (3, "one_bet")):
            self.assertTrue(self.has(self.errs(gate(i, metric="pct_month_gross")), f'gate "{name}" "metric"'))

    def test_regression_money_gate_on_units(self):
        e = self.errs(lambda g: g["pass"][2].update(metric="units", value=5.0))
        self.assertTrue(self.has(e, 'gate "money" "metric": must be "pct_month"'))

    def test_runs_field(self):
        self.assertTrue(self.has(self.errs(lambda g: g.pop("runs")), '"runs"'))
        for bad in ([], "screen.py", [1], [""], ["probe_x.py"], ["lib/screen.py"], ["screen.sh"], ['screen.py "a']):
            self.assertTrue(self.has(self.errs(lambda g: g.update(runs=bad)), '"runs"'), bad)
        self.assertEqual(self.errs(lambda g: g.update(runs=["screen.py perps", "screen.py sim --days 30"])), [])
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "screen.py").write_text("")
            self.assertEqual(self.errs(folder=Path(t)), [])
            self.assertTrue(self.has(self.errs(lambda g: g.update(runs=["screen.py", "sim.py"]), folder=Path(t)),
                                     "sim.py does not exist"))

    def test_measurement_needs_no_charter_gates(self):
        m = {"kind": "measurement", "unit": "snapshot", "runs": ["measure.py"],
             "void": [{"metric": "units", "op": "<", "value": 30}],
             "pass": [{"name": "fill_share", "metric": "fill_share", "op": ">=", "value": 0.5}]}
        self.assertEqual(sc.check_gates(m, BAR), [])
        self.assertTrue(any('"pass"' in x for x in sc.check_gates({**m, "pass": []}, BAR)))


class Fix(Base):
    def setUp(self) -> None:
        super().setUp()
        self.d = self.screen(scripts={"screen.py": SCRIPT, "probe_cov.py": "print('coverage')\n",
                                      "params.json": '{"theta": 0.08}'})
        self.freeze()

    def test_refuses_changed_protocol_gates_or_inputs(self):
        (self.d / "screen.py").write_text(SCRIPT + "# bug fixed\n")
        (self.d / "PROTOCOL.md").write_text(PROTOCOL + "\nmore\n")
        self.assertIn("PROTOCOL.md", self.refused(self.freeze, fix="bug"))
        (self.d / "PROTOCOL.md").write_text(PROTOCOL)
        (self.d / "gates.json").write_text(json.dumps(gates(runs=["screen.py", "screen.py --again"])))
        self.assertIn("gates.json", self.refused(self.freeze, fix="bug"))
        (self.d / "gates.json").write_bytes((self.d / ".frozen" / "gates.json").read_bytes())
        (self.d / "params.json").write_text('{"theta": 0.05}')
        msg = self.refused(self.freeze, fix="bug")
        self.assertIn("params.json", msg)
        self.assertIn("inputs never change", msg)

    def test_accepts_changed_script_and_commits_it_with_its_diff(self):
        old_sha = sc.c.sha256(self.d / "screen.py")
        (self.d / "screen.py").write_text(SCRIPT.replace('print("ran", sys.argv[1:])', 'print("ran")'))
        res = self.freeze(fix="off-by-one\nin the date loop")
        ln = res["line"]
        self.assertEqual((ln["action"], ln["changed"], ln["reason"]), ("fix", ["screen.py"],
                                                                      "off-by-one\nin the date loop"))
        self.assertEqual((ln["s"], ln["bar_t"], ln["kind"]), (29, round(BAR, 4), "screen"))
        self.assertIsNone(res["warning"])
        self.assertRegex(ln["diffs"][0], r"^fixes/\d{8}-\d{6}-screen\.py\.diff$")
        self.assertEqual(ln["subject"], git(self.root, "log", "-1", "--format=%s").strip())
        self.assertTrue(ln["subject"].startswith(f"screen fix: {NEW} "))
        self.assertIn("off-by-one", git(self.root, "log", "-1", "--format=%b"))
        files = set(git(self.root, "show", "--name-only", "--format=", "HEAD").split())
        self.assertEqual(files, {f"screens/{NEW}/screen.py", f"screens/{NEW}/.frozen/screen.py",
                                 f"screens/{NEW}/{ln['diffs'][0]}", sc.LEDGER})
        self.assertEqual([r["action"] for r in self.ledger()], ["freeze", "commit", "fix", "commit"])
        self.assertEqual(self.ledger()[2]["diffs"], ln["diffs"])
        diff = (self.d / ln["diffs"][0]).read_text().splitlines()
        self.assertEqual(diff[:3], ["# reason: off-by-one in the date loop", f"# old sha256: {old_sha}",
                                    f"# new sha256: {sc.c.sha256(self.d / 'screen.py')}"])
        self.assertEqual(diff[3:5], ["--- a/screen.py", "+++ b/screen.py"])
        self.assertIn('-print("ran", sys.argv[1:])', diff)
        self.assertIn('+print("ran")', diff)
        self.assertIn("diffs: screens/", sc.freeze_report(res))
        self.assertFalse(any(n.startswith(("fixes", ".frozen")) for n in ln["files"]))
        self.assertEqual((self.d / ".frozen" / "screen.py").read_text(), (self.d / "screen.py").read_text())

    def test_added_removed_and_nested_scripts_with_diffs_from_and_to_empty(self):
        (self.d / "lib").mkdir()
        (self.d / "lib" / "phase2.py").write_text("print(2)\n")
        ln = self.freeze(fix="split the sim into its own module")["line"]
        self.assertEqual(ln["changed"], ["lib/phase2.py"])
        self.assertRegex(ln["diffs"][0], r"-lib__phase2\.py\.diff$")
        added = (self.d / ln["diffs"][0]).read_text()
        self.assertIn("# old sha256: none (script added)", added)
        self.assertIn("+print(2)", added)
        (self.d / "lib" / "phase2.py").unlink()
        res = self.freeze(fix="phase2 merged back")
        self.assertEqual(res["line"]["changed"], ["lib/phase2.py"])
        self.assertNotIn("lib/phase2.py", res["line"]["files"])
        tracked = git(self.root, "ls-files")
        self.assertNotIn(f"screens/{NEW}/lib/phase2.py", tracked)
        self.assertNotIn(f"screens/{NEW}/.frozen/lib/phase2.py", tracked)
        removed = (self.d / res["line"]["diffs"][0]).read_text()
        self.assertIn("# new sha256: none (script removed)", removed)
        self.assertIn("-print(2)", removed)

    def test_diff_comes_from_the_frozen_copy_not_head(self):
        frozen_sha = sc.c.sha256(self.d / "screen.py")
        (self.d / "screen.py").write_text(SCRIPT + "# edit 1, committed by a save step without a fix\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "lab: save step")
        (self.d / "screen.py").write_text(SCRIPT + "# edit 1, committed by a save step without a fix\n# edit 2\n")
        res = self.freeze(fix="two edits")
        self.assertIsNone(res["warning"])
        diff = (self.d / res["line"]["diffs"][0]).read_text()
        self.assertIn(f"# old sha256: {frozen_sha}", diff)
        self.assertIn("+# edit 1", diff)
        self.assertIn("+# edit 2", diff)

    def test_head_fallback_only_when_the_copy_is_missing(self):
        (self.d / ".frozen" / "screen.py").unlink()
        (self.d / "screen.py").write_text(SCRIPT + "# fix\n")
        res = self.freeze(fix="fix")                                         # HEAD still holds the frozen text
        self.assertIsNone(res["warning"])
        self.assertIn("+# fix", (self.d / res["line"]["diffs"][0]).read_text())
        (self.d / ".frozen" / "screen.py").write_text("tampered\n")
        (self.d / "screen.py").write_text(SCRIPT + "# fix 2\n")
        res = self.freeze(fix="fix 2")                                       # a wrong copy is not replaced by HEAD
        self.assertEqual(res["line"]["diffs"], [])
        self.assertIn("neither .frozen/screen.py nor git HEAD", res["warning"])
        self.assertIsNotNone(res["commit"])

    def test_no_diff_when_neither_copy_nor_head_holds_the_frozen_text(self):
        (self.d / ".frozen" / "screen.py").unlink()
        (self.d / "screen.py").write_text(SCRIPT + "# edit 1\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "lab: save step")
        (self.d / "screen.py").write_text(SCRIPT + "# edit 2\n")
        res = self.freeze(fix="two edits")
        self.assertEqual(res["line"]["diffs"], [])
        self.assertIn("neither .frozen/screen.py nor git HEAD", res["warning"])

    def test_diffs_in_the_same_second_do_not_overwrite(self):
        (self.d / "screen.py").write_text(SCRIPT + "#\n")
        prev = self.ledger()[0]["files"]
        line = {"at": "2026-12-02T10:00:00Z", "reason": "r", "changed": ["screen.py"],
                "files": sc.digests(self.d, sc.frozen_names(self.d, ["params.json"]))}
        a, _ = sc.fix_diffs(self.root, NEW, line, prev)
        b, _ = sc.fix_diffs(self.root, NEW, line, prev)
        self.assertEqual((a, b), (["fixes/20261202-100000-screen.py.diff"], ["fixes/20261202-100000-screen.py-2.diff"]))

    def test_run_gate_refuses_anything_under_fixes_or_frozen(self):
        (self.d / "fixes").mkdir()
        (self.d / "fixes" / "probe_x.py").write_text("print(1)\n")
        self.assertIn("fixes/", self.refused(self.gate, "fixes/probe_x.py"))
        self.assertIn(".frozen/", self.refused(self.gate, ".frozen/screen.py"))

    def test_refuses_nothing_changed_empty_reason_or_no_freeze(self):
        self.assertIn("nothing to record", self.refused(self.freeze, fix="bug"))
        (self.d / "screen.py").write_text(SCRIPT + "#\n")
        self.assertIn("needs a reason", self.refused(self.freeze, fix="  "))
        self.screen(name="2026-12-02-other")
        self.assertIn("no freeze yet", self.refused(self.freeze, "2026-12-02-other", fix="bug"))


class RunGate(Base):
    def setUp(self) -> None:
        super().setUp()
        self.d = self.screen()

    def test_before_the_freeze_only_probes_run(self):
        self.assertIn("--freeze-screen", self.refused(self.gate))
        self.assertEqual(self.gate("probe_cov.py", args=["--any", "thing"]), NEW)

    def test_frozen_script_runs_and_a_modified_one_is_refused(self):
        self.freeze()
        self.assertEqual(self.gate(), NEW)
        (self.d / "screen.py").write_text(SCRIPT + "# edit\n")
        msg = self.refused(self.gate)
        self.assertIn("screen.py changed", msg)
        self.assertIn(f"--freeze-screen {NEW} --fix", msg)
        self.freeze(fix="edit")
        self.assertEqual(self.gate(), NEW)

    def test_modified_protocol_or_gates_refused_with_new_folder_advice(self):
        self.freeze()
        (self.d / "gates.json").write_text("{}")
        msg = self.refused(self.gate)
        self.assertIn("gates.json differs", msg)
        self.assertIn("new folder", msg)

    def test_any_new_or_missing_script_blocks_every_run(self):
        self.freeze()
        (self.d / "explore.py").write_text("print(1)\n")
        (self.d / "lib").mkdir()
        (self.d / "lib" / "helper.py").write_text("print(1)\n")
        msg = self.refused(self.gate)
        self.assertIn("explore.py is new", msg)
        self.assertIn("lib/helper.py is new", msg)
        (self.d / "explore.py").unlink()
        (self.d / "lib" / "helper.py").unlink()
        (self.d / "probe_cov.py").unlink()
        self.assertIn("probe_cov.py is missing", self.refused(self.gate))

    def test_work_is_never_frozen_and_cannot_run(self):
        (self.d / "work").mkdir()
        (self.d / "work" / "probe_dl.py").write_text("print(1)\n")
        self.assertEqual(self.gate("work/probe_dl.py"), NEW)                 # a probe may run before the freeze
        self.freeze()
        (self.d / "work" / "dl.py").write_text("print(2)\n")                 # work/ changes never block runs
        self.assertEqual(self.gate(), NEW)
        self.assertIn("work/ are never frozen", self.refused(self.gate, "work/probe_dl.py"))

    def test_regression_imported_probe_module_edit_needs_a_fix(self):
        d = self.screen(name="2026-12-02-imports", scripts={
            "screen.py": "from probe_helpers import T\n", "probe_helpers.py": "T = 1.50\n"})
        sc.freeze(self.root, d.name, s=29, bar_t=BAR)
        self.assertEqual(self.gate(name=d.name), d.name)
        (d / "probe_helpers.py").write_text("T = 2.12\n")
        msg = self.refused(self.gate, name=d.name)
        self.assertIn("probe_helpers.py changed", msg)
        self.assertIn("--fix", msg)
        self.assertIn("probe_helpers.py changed", self.refused(self.gate, "probe_helpers.py", name=d.name))

    def test_regression_params_json_edit_blocks_runs(self):
        d = self.screen(name="2026-12-02-params", scripts={"screen.py": SCRIPT, "params.json": '{"theta": 0.08}'})
        sc.freeze(self.root, d.name, s=29, bar_t=BAR)
        (d / "params.json").write_text('{"theta": 0.02}')
        msg = self.refused(self.gate, name=d.name)
        self.assertIn("params.json differs from its frozen version", msg)
        self.assertIn("inputs never change", msg)

    def test_probes_after_the_freeze_are_frozen_but_take_any_arguments(self):
        self.freeze()
        self.assertEqual(self.gate("probe_cov.py", args=["--markets", "all"]), NEW)
        (self.d / "probe_cov.py").write_text("print('edited')\n")
        self.assertIn("probe_cov.py changed", self.refused(self.gate, "probe_cov.py"))

    def test_until_the_verdict_non_probe_scripts_run_only_as_frozen_commands(self):
        d = self.screen(name="2026-12-02-phases", gates=gates(runs=["screen.py perps", "screen.py sim --days 30"]),
                        scripts={"screen.py": SCRIPT, "helper.py": ""})
        sc.freeze(self.root, d.name, s=29, bar_t=BAR)
        self.assertEqual(self.gate(name=d.name, args=["perps"]), d.name)
        self.assertEqual(self.gate(name=d.name, args=["sim", "--days", "30"]), d.name)
        for args in ([], ["sim"], ["sim", "--days", "31"], ["perps", "--skip"], ["sim --days 30"]):
            msg = self.refused(self.gate, name=d.name, args=args)
            self.assertIn('frozen in gates.json "runs": screen.py perps; screen.py sim --days 30', msg)
        self.assertIn('"runs"', self.refused(self.gate, "helper.py", name=d.name))

    def test_after_the_verdict_any_frozen_script_any_arguments_and_reopened_restricts_again(self):
        self.freeze()
        self.run_fake(GOOD)
        sc.verdict(self.root, NEW)
        self.assertEqual(self.gate(args=["--explore", "x"]), NEW)
        (self.d / "explore.py").write_text("print('explore')\n")
        self.freeze(fix="add explore.py: exploration after the verdict")
        self.assertEqual(self.gate("explore.py", args=["--any"]), NEW)      # not reopened: still closed
        (self.d / "screen.py").write_text(SCRIPT + "# real bug\n")
        self.freeze(fix="real bug in the frozen script")
        self.assertIn('"runs"', self.refused(self.gate, args=["--explore"]))   # reopened: runs only
        self.assertIn('"runs"', self.refused(self.gate, "explore.py"))

    def test_freeze_from_date_is_gated(self):
        self.assertEqual(sc.FREEZE_FROM, "2026-12-01")
        self.screen(name="2026-12-01-today")
        self.assertIn("no freeze", self.refused(self.gate, name="2026-12-01-today"))
        self.assertIsNotNone(sc.freeze(self.root, "2026-12-01-today", s=29, bar_t=BAR)["commit"])
        self.assertEqual(self.gate(name="2026-12-01-today"), "2026-12-01-today")
        self.screen(name="2026-11-30-yesterday")
        self.assertIn("dated before 2026-12-01", self.refused(sc.freeze, self.root, "2026-11-30-yesterday",
                                                              s=29, bar_t=BAR))

    def test_scripts_outside_a_dated_folder_refused(self):
        (self.root / "screens" / "x.py").write_text("print(1)\n")
        self.assertIn("not inside a screen folder",
                      self.refused(sc.run_gate, self.root, self.root / "screens" / "x.py"))
        (self.root / "screens" / "misc").mkdir()
        self.assertIn("not inside", self.refused(sc.run_gate, self.root, self.root / "screens" / "misc" / "x.py"))

    def test_log_run_records_hashes_and_wrote_results(self):
        self.freeze()
        res = self.d / "results.json"
        self.run_fake(None)                                                  # no results.json at all
        self.run_fake(GOOD)                                                  # created
        os.utime(res, ns=(10**9, 10**9))
        self.run_fake(GOOD)                                                  # same bytes, rewritten: mtime moved
        self.run_fake(None)                                                  # left alone
        r = [x for x in self.ledger() if x["action"] == "run"]
        sha = sc.c.sha256(res)
        self.assertEqual([(x["results_before"], x["results_after"], x["wrote_results"]) for x in r],
                         [(None, None, False), (None, sha, True), (sha, sha, True), (sha, sha, False)])
        self.assertEqual({x["script_sha256"] for x in r}, {sc.c.sha256(self.d / "screen.py")})
        self.assertEqual((r[0]["script"], r[0]["args"], r[0]["exit"], r[0]["seconds"]), ("screen.py", [], 0, 1.0))

    def test_script_sha256_is_the_hash_when_the_run_started(self):
        self.freeze()
        script = self.d / "screen.py"
        at_start = sc.c.sha256(script)
        self.assertEqual(self.gate(), NEW)
        script.write_text(SCRIPT + "# rewritten while running\n")
        sc.log_run(self.root, NEW, script, [], "2026-12-02T00:00:00Z", 0, 1.0)
        sc.log_run(self.root, NEW, script, [], "2026-12-02T00:00:01Z", 0, 1.0)   # no gate record: hash now
        r1, r2 = [r for r in self.ledger() if r["action"] == "run"]
        self.assertEqual((r1["script_sha256"], r2["script_sha256"]), (at_start, sc.c.sha256(script)))


class OldFolders(Base):
    def test_listed_unchanged_scripts_replay_unlogged(self):
        self.old()
        self.assertIsNone(self.gate(name=OLD))
        self.assertIsNone(self.gate("work/dl.py", name=OLD))
        self.assertFalse((self.root / sc.LEDGER).exists())

    def test_new_or_modified_scripts_refused(self):
        d = self.old()
        (d / "new_idea.py").write_text("print(1)\n")
        msg = self.refused(self.gate, "new_idea.py", name=OLD)
        self.assertIn("is not in lab/screens-old.json", msg)
        self.assertIn("replay-only", msg)
        self.assertIn("-notes-<slug>", msg)
        (d / "screen.py").write_text("print('new work in an old folder')\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "lab: save step commits the edit")  # HEAD would vouch for it; the manifest not
        self.assertIn("differs from its version recorded", self.refused(self.gate, name=OLD))

    def test_missing_or_broken_manifest_refuses(self):
        self.old(manifest=False)
        self.assertIn("lab/screens-old.json is missing", self.refused(self.gate, name=OLD))
        (self.root / sc.OLD_MANIFEST).write_text("[]")
        self.assertIn("unreadable", self.refused(self.gate, name=OLD))

    def test_backdated_notes_folder_is_an_old_folder(self):
        self.old()
        d = self.root / "screens" / "2026-11-30-notes-survey"
        d.mkdir()
        (d / "survey.py").write_text("print(1)\n")
        self.assertIn("replay-only", self.refused(self.gate, "survey.py", name=d.name))

    def test_write_old_manifest_once_from_a_clean_tree(self):
        d = self.old(manifest=False)
        self.screen()                                                        # a new folder is not in the manifest
        m = sc.write_old_manifest(self.root)
        self.assertEqual(sorted(m["files"]), [f"screens/{OLD}/screen.py", f"screens/{OLD}/work/dl.py"])
        self.assertEqual(m["files"][f"screens/{OLD}/screen.py"], sc.c.sha256(d / "screen.py"))
        self.assertEqual(json.loads((self.root / sc.OLD_MANIFEST).read_text())["files"], m["files"])
        self.assertIn("exists", self.refused(sc.write_old_manifest, self.root))

    def test_write_old_manifest_refuses_untracked_or_modified_scripts(self):
        d = self.old(manifest=False)
        (d / "extra.py").write_text("print(1)\n")
        self.assertIn(f"screens/{OLD}/extra.py", self.refused(sc.write_old_manifest, self.root))
        (d / "extra.py").unlink()
        (d / "screen.py").write_text("print('edited')\n")
        self.assertIn(f"screens/{OLD}/screen.py", self.refused(sc.write_old_manifest, self.root))
        self.assertFalse((self.root / sc.OLD_MANIFEST).exists())


class Verdict(Base):
    def setUp(self) -> None:
        super().setUp()
        self.d = self.screen()
        self.freeze()

    def verdict(self) -> dict:
        return sc.verdict(self.root, NEW)

    def test_pass(self):
        self.run_fake({**GOOD, "extra": 1.0})
        v = self.verdict()
        self.assertEqual((v["verdict"], v["failed"], v["void_because"]), ("PASS", [], []))
        self.assertEqual(set(v["metrics"]), {"units", "t", "stress_pct_month", "pct_month", "pct_month_without_best"})
        self.assertEqual(json.loads((self.d / "VERDICT.json").read_text())["verdict"], "PASS")
        self.assertEqual((v["s"], v["bar_t"], v["gates"]), (29, round(BAR, 4), GATES))
        self.assertEqual(v["protocol_sha256"], sc.c.sha256(self.d / "PROTOCOL.md"))
        self.assertEqual(v["results_sha256"], sc.c.sha256(self.d / "results.json"))
        self.assertEqual(v["freeze_commit_subject"], self.ledger()[0]["subject"])
        self.assertNotIn("freeze_commit", v)
        self.assertEqual(v["results_run"], {"at": "2026-12-02T10:00:00Z", "script": "screen.py", "args": []})
        self.assertEqual(v["runs"], [{"command": "screen.py", "ok_runs": 1}])
        self.assertEqual(self.ledger()[-1]["action"], "verdict")
        self.assertTrue(sc.verdict_line(v).startswith("PASS: luck t 2.71 >= 2.60"))

    def test_fail_names_the_failed_gates(self):
        self.run_fake({**GOOD, "t": 2.38, "pct_month": 3.1})
        v = self.verdict()
        self.assertEqual((v["verdict"], v["failed"]), ("FAIL", ["luck", "money"]))
        self.assertEqual(sc.verdict_line(v), "FAIL: luck t 2.38 < 2.60; money pct_month 3.10 < 5")

    def test_line_never_shows_a_failed_gate_as_equal(self):
        self.run_fake({**GOOD, "t": 2.5999})
        self.assertEqual(sc.verdict_line(self.verdict()), "FAIL: luck t 2.5999 < 2.6000")
        self.assertEqual(sc.pair(-0.004, 0), ("-0.004", "0"))
        self.assertEqual(sc.pair(2.6, 2.6), ("2.60", "2.60"))

    def test_void_beats_everything(self):
        self.run_fake({**GOOD, "units": 35, "t": 9.0})
        v = self.verdict()
        self.assertEqual((v["verdict"], v["failed"], v["void_because"]), ("VOID", [], ["units 35 < 40"]))
        self.assertEqual(sc.verdict_line(v), "VOID: units 35 < 40")

    def test_missing_or_non_finite_metric_is_no_verdict(self):
        m = dict(GOOD)
        m.pop("pct_month_without_best")
        self.run_fake(m)
        self.assertIn("pct_month_without_best", self.refused(self.verdict))
        self.run_fake({**GOOD, "t": None})
        self.assertIn(": t", self.refused(self.verdict))
        self.run_fake(None, text=json.dumps({"main": GOOD}))
        self.assertIn('"metrics"', self.refused(self.verdict))
        self.assertFalse((self.d / "VERDICT.json").exists())
        self.assertNotIn("verdict", [r["action"] for r in self.ledger()])

    def test_results_must_be_written_by_the_last_runs_command(self):
        (self.d / "results.json").write_text(json.dumps({"metrics": GOOD}))         # by hand
        self.assertIn('"screen.py", has no successful run', self.refused(self.verdict))
        self.run_fake(GOOD, code=1)                                                   # a failed run
        self.assertIn("has no successful run", self.refused(self.verdict))
        self.run_fake(GOOD)
        (self.d / "results.json").write_text(json.dumps({"metrics": {**GOOD, "t": 9.9}}))   # edited after the run
        msg = self.refused(self.verdict)
        self.assertIn("results.json changed after it", msg)
        self.assertIn(f"--run screens {NEW}/screen.py", msg)

    def test_regression_results_written_by_a_probe(self):
        self.run_fake({**GOOD, "t": 9.0}, script="probe_cov.py")              # a probe writes results after the freeze
        self.assertIn("has no successful run", self.refused(self.verdict))
        self.assertIn('"runs"', self.refused(self.gate, args=["--skip"]))     # the skip flag is no frozen command
        self.run_fake(None)                                                   # the frozen command did not write it
        self.assertIn("it did not write results.json", self.refused(self.verdict))
        self.run_fake(GOOD)
        self.assertEqual(self.verdict()["metrics"]["t"], 2.71)

    def test_multi_command_runs_use_the_last_and_count_each(self):
        d = self.screen(name="2026-12-02-phases", gates=gates(runs=["screen.py perps", "screen.py sim"]))
        sc.freeze(self.root, d.name, s=29, bar_t=BAR)
        self.run_fake(None, name=d.name, args=["perps"])
        self.run_fake(None, name=d.name, args=["perps"])
        self.run_fake(GOOD, name=d.name, args=["perps"])                       # a phase that wrote results: not enough
        self.assertIn('"screen.py sim", has no successful run', self.refused(sc.verdict, self.root, d.name))
        self.run_fake(GOOD, name=d.name, args=["sim"])
        v = sc.verdict(self.root, d.name)
        self.assertEqual(v["results_run"]["args"], ["sim"])
        self.assertEqual(v["runs"], [{"command": "screen.py perps", "ok_runs": 3}, {"command": "screen.py sim",
                                                                                     "ok_runs": 1}])

    def test_frozen_files_must_be_unchanged(self):
        self.run_fake(GOOD)
        (self.d / "screen.py").write_text(SCRIPT + "# later edit\n")
        self.assertIn("screen.py", self.refused(self.verdict))

    def test_no_freeze_no_verdict(self):
        self.screen(name="2026-12-02-other")
        self.assertIn("no freeze", self.refused(sc.verdict, self.root, "2026-12-02-other"))

    def test_final_until_a_fix_of_a_frozen_file_then_supersedes(self):
        self.run_fake({**GOOD, "t": 2.0})
        first = self.verdict()
        self.assertEqual(first["verdict"], "FAIL")
        self.run_fake(GOOD)
        self.assertIn("final", self.refused(self.verdict))
        (self.d / "screen.py").write_text(SCRIPT + "# the stress cost was applied twice\n")
        self.freeze(fix="the stress cost was applied twice")
        self.assertIn("has no successful run", self.refused(self.verdict))    # results from before the fix do not count
        self.run_fake(GOOD)
        second = self.verdict()
        self.assertEqual((second["verdict"], second["supersedes"]), ("PASS", first["at"]))
        self.assertIn("final", self.refused(self.verdict))

    def test_exploration_scripts_do_not_reopen_a_verdict(self):
        self.run_fake(GOOD)
        self.verdict()
        (self.d / "explore.py").write_text("print('explore')\n")
        self.freeze(fix="add explore.py: exploration after the verdict")
        (self.d / "explore.py").write_text("print('explore more')\n")
        self.freeze(fix="explore.py: more")
        self.run_fake(None, script="explore.py", args=["--anything"])
        msg = self.refused(self.verdict)
        self.assertIn("final", msg)
        self.assertIn("adding exploration scripts does not", msg)

    def test_hand_written_verdict_file_refused(self):
        self.run_fake(GOOD)
        (self.d / "VERDICT.json").write_text('{"verdict": "PASS"}')
        self.assertIn("not written by the harness", self.refused(self.verdict))

    def test_measurement_go_no_go(self):
        g = {"kind": "measurement", "unit": "snapshot", "runs": ["screen.py"],
             "void": [{"metric": "units", "op": "<", "value": 30}],
             "pass": [{"name": "depth", "metric": "depth_usd", "op": ">=", "value": 500}]}
        d = self.screen(name="2026-12-02-capacity", gates=g)
        sc.freeze(self.root, d.name, s=29, bar_t=BAR)
        self.run_fake({"units": 50, "depth_usd": 800}, name=d.name)
        self.assertEqual(sc.verdict(self.root, d.name)["verdict"], "GO")
        d2 = self.screen(name="2026-12-02-capacity-b", gates=g)
        sc.freeze(self.root, d2.name, s=29, bar_t=BAR)
        self.run_fake({"units": 50, "depth_usd": 100}, name=d2.name)
        v = sc.verdict(self.root, d2.name)
        self.assertEqual((v["verdict"], sc.verdict_line(v)), ("NO-GO", "NO-GO: depth depth_usd 100 < 500"))

    def test_frozen_no_verdict_and_pending_screen_count(self):
        self.screen(name="2026-12-03-second")
        sc.freeze(self.root, "2026-12-03-second", s=30, bar_t=BAR)
        self.screen(name="2026-12-03-capacity", gates={
            "kind": "measurement", "unit": "snapshot", "runs": ["screen.py"],
            "void": [{"metric": "units", "op": "<", "value": 30}],
            "pass": [{"name": "depth", "metric": "depth_usd", "op": ">=", "value": 500}]})
        sc.freeze(self.root, "2026-12-03-capacity", s=31, bar_t=BAR)
        self.assertEqual(sc.frozen_no_verdict(self.root), [NEW, "2026-12-03-second", "2026-12-03-capacity"])
        self.assertEqual(sc.pending_screen_count(self.root), 2)               # a measurement does not count in S
        self.run_fake(GOOD)
        self.verdict()
        self.assertEqual(sc.frozen_no_verdict(self.root), ["2026-12-03-second", "2026-12-03-capacity"])
        self.assertEqual(sc.pending_screen_count(self.root), 1)

    def test_ledger_line_that_is_json_but_not_an_object(self):
        with open(self.root / sc.LEDGER, "a") as f:
            f.write("[1, 2]\n")
        for fn in (sc.ledger, sc.frozen_no_verdict, sc.pending_screen_count):
            self.assertIn("line 3 is JSON but not an object", self.refused(fn, self.root))


class Notes(Base):
    """Research folders (<date>-notes-<slug>): any script runs without a freeze and is logged; no freeze, no verdict."""
    N = "2026-12-02-notes-venue-survey"

    def setUp(self) -> None:
        super().setUp()
        self.d = self.root / "screens" / self.N
        (self.d / "work").mkdir(parents=True)
        (self.d / "survey.py").write_text("print('mids of 12 markets')\n")
        (self.d / "work" / "shape.py").write_text("print(1)\n")

    def test_any_script_runs_without_a_freeze_and_is_logged(self):
        for s in ("survey.py", "work/shape.py"):
            self.assertEqual(sc.run_gate(self.root, self.d / s, ["--any"]), self.N)
            sc.log_run(self.root, self.N, self.d / s, ["x"], "2026-12-02T00:00:00Z", 0, 0.5)
        rows = self.ledger()
        self.assertEqual([(r["action"], r["script"]) for r in rows], [("run", "survey.py"), ("run", "work/shape.py")])
        self.assertEqual(rows[0]["script_sha256"], sc.c.sha256(self.d / "survey.py"))
        self.assertEqual(sc.frozen_no_verdict(self.root), [])

    def test_freeze_fix_and_verdict_refused(self):
        (self.d / "PROTOCOL.md").write_text(PROTOCOL)
        (self.d / "gates.json").write_text(json.dumps(GATES))
        for msg in (self.refused(self.freeze, self.N), self.refused(self.freeze, self.N, fix="bug"),
                    self.refused(sc.verdict, self.root, self.N)):
            self.assertIn("notes folder", msg)
            self.assertIn("never gets a freeze, a verdict or a strategies row", msg)
        self.assertEqual(self.ledger(), [])

    def test_only_the_notes_prefix_counts(self):
        self.assertTrue(sc.is_notes(self.N))
        for name in ("2026-12-02-notes", "2026-12-02-notesx-a", "2026-12-02-my-notes-a"):
            self.assertFalse(sc.is_notes(name), name)


class NoGit(Base):
    use_git = False

    def test_not_a_checkout_still_freezes_with_a_warning(self):
        self.screen()
        res = self.freeze()
        self.assertIsNone(res["commit"])
        self.assertIn("not a git checkout", res["warning"])
        self.assertEqual([r["action"] for r in self.ledger()], ["freeze"])
        self.assertIn("WARNING", sc.freeze_report(res))
        self.assertTrue((self.root / "screens" / NEW / ".frozen" / "screen.py").is_file())

    def test_fix_without_git_diffs_against_the_frozen_copy(self):
        d = self.screen()
        self.freeze()
        (d / "screen.py").write_text(SCRIPT + "# fix\n")
        res = self.freeze(fix="fix")
        self.assertEqual(len(res["line"]["diffs"]), 1)
        self.assertIn("+# fix", (d / res["line"]["diffs"][0]).read_text())
        self.assertNotIn("no fix diff", res["warning"])
        self.assertEqual(self.ledger()[-1]["action"], "fix")

    def test_fix_without_git_or_copy_records_no_diff(self):
        d = self.screen()
        self.freeze()
        (d / ".frozen" / "screen.py").unlink()
        (d / "screen.py").write_text(SCRIPT + "# fix\n")
        res = self.freeze(fix="fix")
        self.assertEqual(res["line"]["diffs"], [])
        self.assertIn("no fix diff for screen.py", res["warning"])

    def test_old_folder_uses_the_manifest_without_git(self):
        self.old()
        self.assertIsNone(self.gate(name=OLD))
        (self.root / "screens" / OLD / "new.py").write_text("print(1)\n")
        self.assertIn("is not in lab/screens-old.json", self.refused(self.gate, "new.py", name=OLD))
        (self.root / sc.OLD_MANIFEST).unlink()
        self.assertIn("is missing", self.refused(self.gate, name=OLD))
        self.assertIn("not a git checkout", self.refused(sc.write_old_manifest, self.root))


class GitTrouble(Base):
    def test_git_missing_still_freezes_and_replays_old_folders(self):
        self.old()
        d = self.screen()
        old = sc.GIT
        sc.GIT = "git-that-does-not-exist-here"
        try:
            res = self.freeze()
            self.assertIsNone(self.gate(name=OLD))                           # the manifest needs no git
            (d / "screen.py").write_text(SCRIPT + "# fix\n")
            fix = self.freeze(fix="fix")
        finally:
            sc.GIT = old
        self.assertIsNone(res["commit"])
        self.assertIn("not installed", res["warning"])
        self.assertEqual(len(fix["line"]["diffs"]), 1)                       # diffed against .frozen/
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "2")

    def test_failed_commit_unstages_what_it_staged(self):
        self.screen()
        (self.root / "staged.txt").write_text("someone's\n")
        git(self.root, "add", "staged.txt")
        hooks = self.root / ".hooks"
        hooks.mkdir()
        (hooks / "pre-commit").write_text("#!/bin/sh\nexit 1\n")
        (hooks / "pre-commit").chmod(0o755)
        git(self.root, "config", "core.hooksPath", str(hooks))
        res = self.freeze()
        self.assertIsNone(res["commit"])
        self.assertIn("git commit failed", res["warning"])
        self.assertEqual(git(self.root, "diff", "--cached", "--name-only").split(), ["staged.txt"])
        self.assertEqual([r["action"] for r in self.ledger()], ["freeze"])
        self.assertEqual(self.gate(), NEW)                                   # the ledger counts


class Books(unittest.TestCase):
    """tick.py's zero-token pull of the order-book record (lab/bookpull.py is another package's file)."""

    def run_books(self, pull=None, status=None, rl=None, missing=False):
        old = tick.books_module
        mod = types.SimpleNamespace(pull=pull or (lambda dry=False: {}), status=status or (lambda: {}))
        tick.books_module = (lambda: (None, None)) if missing else (lambda: (mod, None))
        warn, rl = [], {} if rl is None else rl
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                tick.tick_books(rl, warn, dry=True)
        finally:
            tick.books_module = old
        return warn, rl

    def test_error_warns_once_a_day(self):
        warn, rl = self.run_books(pull=lambda dry=False: {"ok": False, "error": "x" * 400})
        self.assertEqual(warn, ["запись цен: ошибка " + "x" * 150])
        warn, _ = self.run_books(pull=lambda dry=False: {"ok": False, "error": "again"}, rl=rl)
        self.assertEqual(warn, [])

    def test_stale_record_warns(self):
        warn, _ = self.run_books(pull=lambda dry=False: {"ok": True, "error": None, "age_min": 47.2})
        self.assertEqual(warn, ["запись цен стоит: последнему снимку 47 мин"])
        warn, rl = self.run_books(pull=lambda dry=False: {"ok": True, "error": None, "age_min": 12})
        self.assertEqual((warn, rl), ([], {}))

    def test_skip_missing_module_and_a_raising_pull(self):
        warn, rl = self.run_books(pull=lambda dry=False: {"ok": False, "skipped": "not due", "error": "x"})
        self.assertEqual((warn, rl), ([], {}))
        self.assertEqual(self.run_books(missing=True), ([], {}))

        def boom(dry=False):
            raise RuntimeError("bug")
        warn, _ = self.run_books(pull=boom)
        self.assertEqual(warn, ["запись цен: ошибка RuntimeError('bug')"])

    def test_pull_gets_dry(self):
        seen = []
        self.run_books(pull=lambda dry=False: seen.append(dry) or {"ok": True})
        self.assertEqual(seen, [True])

    def test_digest_line(self):
        sets = {"updated": "2026-12-01T15:00:00Z", "step_s": 300, "sets": {   # bookpull's status.json shape
            "pm": {"coverage_24h": 0.973, "target_coverage": 0.95}, "kx": {"coverage_24h": 0.999, "target_coverage": 0.95}}}
        self.assertEqual(tick.books_digest_line(sets), "Запись цен: 97% времени за сутки (цель 95%).")
        self.assertEqual(tick.books_digest_line({"coverage_24h": 0.88}), "Запись цен: 88% времени за сутки.")
        self.assertIsNone(tick.books_digest_line({}))
        self.assertIsNone(tick.books_digest_line({"sets": {"pm": {"coverage_24h": None, "target_coverage": 0.95}}}))


class Cli(unittest.TestCase):
    """The real tick.py commands on a throwaway copy of the harness files (a temp git repo)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "lab" / "state").mkdir(parents=True)
        for f in ("tick.py", "common.py", "screens.py"):
            shutil.copy(REPO / "lab" / f, self.root / "lab" / f)
        (self.root / "knowledge").mkdir()
        rows = "".join(f"| {i} | x | y | z | Dev screen {i} | no |\n" for i in range(1, 29))
        (self.root / "knowledge" / "strategies.md").write_text("| # | a | b | c | How | v |\n|---|\n" + rows)
        old = self.root / "screens" / OLD
        old.mkdir(parents=True)
        (old / "replay.py").write_text("print('old screen ran')\n")       # committed below: a past screen
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "init")
        sc.write_old_manifest(self.root)
        self.d = self.root / "screens" / NEW
        self.d.mkdir(parents=True)
        (self.d / "PROTOCOL.md").write_text(PROTOCOL)
        (self.d / "gates.json").write_text(json.dumps(GATES))
        (self.d / "screen.py").write_text(SCRIPT)
        (self.d / "probe_cov.py").write_text("print('3 markets')\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def tick(self, *args: str, metrics: dict | None = None) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "LAB_ROLE"}
        if metrics is not None:
            env["SCREEN_METRICS"] = json.dumps(metrics)
        return subprocess.run([sys.executable, "-I", "lab/tick.py", *args], cwd=self.root, capture_output=True,
                              text=True, env=env, timeout=120)

    def test_freeze_run_verdict(self):
        r = self.tick("--run", "screens", f"{NEW}/screen.py")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no freeze", r.stderr)
        self.assertFalse((self.d / "results.json").exists())
        self.assertIn("3 markets", self.tick("--run", "screens", f"{NEW}/probe_cov.py").stdout)
        r = self.tick("--freeze-screen", NEW)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("bar t 2.5951", r.stdout)
        self.assertIn(f"screen freeze: {NEW}", git(self.root, "log", "-1", "--format=%s"))
        r = self.tick("--run", "screens", f"{NEW}/screen.py", metrics={**GOOD, "t": 2.38})
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.tick("--screen-verdict", NEW)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], "FAIL: luck t 2.38 < 2.60")
        r = self.tick("--screen-verdict", NEW)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("final", r.stderr)
        runs = [x for x in sc.ledger(self.root) if x["action"] == "run"]
        self.assertEqual([(x["script"], x["exit"], x["wrote_results"]) for x in runs],
                         [("probe_cov.py", 0, False), ("screen.py", 0, True)])
        self.assertEqual(json.loads((self.d / "VERDICT.json").read_text())["s"], 29)

    def test_run_arguments_must_match_runs(self):
        src = (self.root / "lab" / "tick.py").read_text()
        if not re.search(r"run_gate\(c\.ROOT,\s*script,\s*a\[3:\]\)", src):
            self.skipTest("lab/tick.py does not pass the script's arguments to run_gate yet")
        (self.d / "gates.json").write_text(json.dumps(gates(runs=["screen.py sim"])))
        self.assertEqual(self.tick("--freeze-screen", NEW).returncode, 0)
        r = self.tick("--run", "screens", f"{NEW}/screen.py", "sim", "--skip")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('"runs"', r.stderr)
        r = self.tick("--run", "screens", f"{NEW}/screen.py", "sim", metrics=GOOD)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.tick("--screen-verdict", NEW).stdout.splitlines()[0][:5], "PASS:")

    def test_older_folder_replays_listed_scripts_only_and_is_not_logged(self):
        r = self.tick("--run", "screens", f"{OLD}/replay.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("old screen ran", r.stdout)
        (self.root / "screens" / OLD / "new_idea.py").write_text("print('should not run')\n")
        r = self.tick("--run", "screens", f"{OLD}/new_idea.py")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("replay-only", r.stderr)
        self.assertNotIn("should not run", r.stdout)
        self.assertFalse((self.root / sc.LEDGER).exists())

    def test_notes_run_without_freeze_is_logged(self):
        n = self.root / "screens" / "2026-12-01-notes-survey"
        n.mkdir()
        (n / "survey.py").write_text("print('12 venues')\n")
        r = self.tick("--run", "screens", "2026-12-01-notes-survey/survey.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("12 venues", r.stdout)
        row = sc.ledger(self.root)[-1]
        self.assertEqual((row["folder"], row["action"], row["script"], row["exit"]),
                         ("2026-12-01-notes-survey", "run", "survey.py", 0))
        self.assertEqual(row["script_sha256"], sc.c.sha256(n / "survey.py"))
        r = self.tick("--freeze-screen", "2026-12-01-notes-survey")
        self.assertIn("notes folder", r.stderr)

    def test_usage_errors(self):
        self.assertNotEqual(self.tick("--freeze-screen").returncode, 0)
        r = self.tick("--freeze-screen", NEW, "--fix")
        self.assertIn("refused", r.stderr)


if __name__ == "__main__":
    unittest.main()
