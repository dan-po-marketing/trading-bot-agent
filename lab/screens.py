"""Development screens with a frozen protocol and a verdict by a fixed rule. The how-to is screens/README.md.

Why: a review of the screens found that nothing outside a screen's own script showed its protocol was fixed before the
data run, and that the director, not a rule, turned numbers into verdicts (14 of 43 labels did not match the primary
record). The threat is an honest but drifting director, not an adversary: the frozen order and the verdict hold by
construction, and everything else is logged for the observer. For folders dated FREEZE_FROM or later the harness
  1. freezes PROTOCOL.md, gates.json, the inputs and every script (probes included) in a git commit of their own, with
     copies in .frozen/, before any data script may run (`tick.py --freeze-screen`);
  2. starts a script (`tick.py --run screens`) only while the folder's scripts and inputs are exactly the frozen ones,
     and, until the verdict, a non-probe script only as one of the command lines frozen in gates.json "runs";
  3. computes the verdict from the frozen gates and the results.json that the latest successful run of the last "runs"
     command wrote (`tick.py --screen-verdict`), and never rewrites it unless a later fix changed a file frozen then.
Two other kinds of folder close the paths around that:
  - a notes folder (`<date>-notes-<slug>`, dated FREEZE_FROM or later) holds research that is not a screen (map
    reviews, venue surveys, data shape). Any script runs there without a freeze and every run is logged for the
    observer's audit; a notes folder never gets a freeze, a verdict or a strategies row.
  - a folder dated before FREEZE_FROM is replay-only: a script runs only if lab/screens-old.json lists it with its
    current sha256 (written once from the committed tree; roles cannot write lab/*.json).

Every function takes the repo root, so tests can use a temporary folder; lab/tick.py passes c.ROOT, S and the bar.

The ledger lab/state/screens.jsonl gets one JSON line per action: freeze, fix, commit, run, verdict. A freeze or fix line
goes into its own commit with the frozen files; it names that commit's subject ("screen freeze: <folder> <12 hex>"),
which survives the save step's `git pull --rebase`. The sha the commit had when it was made follows in a separate
"commit" line ("sha_at_commit"), left uncommitted for the save step; that leftover change also guarantees the step
finds something to commit, so it pushes the freeze commit too.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import math
import operator
import re
import shlex
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # -I drops the script dir; we need `lab`
from lab import common as c  # noqa: E402

FREEZE_FROM = "2026-12-01"          # folders dated on or after this need a freeze; older ones are replay-only
LEDGER = "lab/state/screens.jsonl"
OLD_MANIFEST = "lab/screens-old.json"   # sha256 of every script in a folder dated before FREEZE_FROM
MIN_VOID_UNITS = 30                 # every screen is void below at least this many independent units
HEADINGS = ("Mechanism", "Data", "Rules", "Costs", "Control", "Bar", "Power")
FOLDER_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")
NOTES_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-notes-[a-z0-9-]+$")   # research folders: no freeze, no verdict, logged runs
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
SKIP_DIRS = ("fixes", ".frozen", "work")    # never frozen: fix diffs, frozen copies, downloads and caches
INPUT_EXT = (".json", ".yaml", ".yml", ".toml", ".csv", ".txt")   # top-level inputs, frozen when present at the freeze
NOT_INPUTS = ("results.json", "VERDICT.json", "gates.json")
OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
NOT = {"<": ">=", "<=": ">", ">": "<=", ">=": "<"}
# The charter's bars ("Pass", "Funnel") as floors: a screen's gates may be stricter, never looser. Luck's floor is the
# screen bar for this S. Each entry: (required metric, required op, lowest allowed value).
FLOORS = {"luck": ("t", ">=", None), "stress": ("stress_pct_month", ">", 0.0), "money": ("pct_month", ">=", 5.0),
          "one_bet": ("pct_month_without_best", ">=", 2.5)}
CHARTER_METRICS = ("t", "pct_month", "stress_pct_month", "pct_month_without_best")
BAR_EPS = 1e-9                      # float noise only: a luck gate below the bar is refused, however close
WORDS = {"screen": ("PASS", "FAIL"), "measurement": ("GO", "NO-GO")}
GIT = "git"
BOT = ["-c", "user.name=lab-bot", "-c", "user.email=lab-bot@users.noreply.github.com", "-c", "commit.gpgsign=false"]
TICK = ".venv/bin/python -I lab/tick.py"


class ScreenError(Exception):
    """A refusal. The message names what is wrong and the command that fixes it."""


# ---------- reading ----------

def finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def folder_path(root: Path, folder: str) -> tuple[str, Path]:
    name = folder.strip().removeprefix("screens/").strip("/")
    if not FOLDER_RE.match(name):
        raise ScreenError(f"'{folder}' is not a screen folder name: use <YYYY-MM-DD>-<slug> "
                          "(lowercase letters, digits and dashes after the date)")
    try:
        date.fromisoformat(name[:10])
    except ValueError:
        raise ScreenError(f"'{name}' does not start with a real date") from None
    return name, root / "screens" / name


def gated(name: str) -> bool:
    return name[:10] >= FREEZE_FROM


def is_notes(name: str) -> bool:
    return bool(NOTES_RE.match(name))


def not_notes(name: str, what: str) -> None:
    if is_notes(name):
        raise ScreenError(f"screens/{name} is a notes folder (surveys, reviews, data shape): a notes folder never gets "
                          f"a freeze, a verdict or a strategies row, so {what} refuses it. A screen goes in a folder "
                          "whose slug does not start with 'notes-'")


def ledger(root: Path) -> list[dict]:
    p = root / LEDGER
    if not p.exists():
        return []
    rows = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            raise ScreenError(f"{LEDGER} line {i} is not JSON: repair that line by hand first") from None
        if not isinstance(r, dict):
            raise ScreenError(f"{LEDGER} line {i} is JSON but not an object: repair that line by hand first")
        rows.append(r)
    return rows


def history(root: Path, name: str) -> list[dict]:
    return [r for r in ledger(root) if r.get("folder") == name]


def last_index(rows: list[dict], *actions: str) -> int | None:
    return max((i for i, r in enumerate(rows) if r.get("action") in actions), default=None)


def script_names(d: Path) -> list[str]:
    """Every *.py in the folder at any depth, probes included, except under fixes/, .frozen/ and work/."""
    if not d.is_dir():
        return []
    return sorted(p.relative_to(d).as_posix() for p in d.rglob("*.py")
                  if p.is_file() and p.relative_to(d).parts[0] not in SKIP_DIRS)


def input_names(d: Path) -> list[str]:
    """Top-level inputs (params.json, ticker lists): files with an INPUT_EXT extension, except results and gates."""
    return sorted(p.name for p in d.iterdir() if p.is_file() and p.suffix.lower() in INPUT_EXT
                  and p.name not in NOT_INPUTS)


def frozen_names(d: Path, inputs: list[str] | None = None) -> list[str]:
    """What a freeze covers. A first freeze takes the inputs present now; a fix keeps the first freeze's inputs, so a
    file a run writes later at the top level is never frozen."""
    return ["PROTOCOL.md", "gates.json", *(input_names(d) if inputs is None else inputs), *script_names(d)]


def digests(d: Path, names) -> dict[str, str | None]:
    return {n: c.sha256(d / n) if (d / n).is_file() else None for n in names}


def missing_headings(text: str) -> list[str]:
    """The required words that no `##` heading contains as a whole word ("## Statistics and bar" holds Bar)."""
    heads = re.findall(r"^##(?!#)[ \t]*(.+?)[ \t]*$", text, re.M)
    return [w for w in HEADINGS if not any(re.search(rf"\b{w}\b", h, re.I) for h in heads)]


def parse_runs(g: dict) -> list[list[str]]:
    """gates.json "runs" as argv lists: ["screen.py perps"] -> [["screen.py", "perps"]]."""
    return [shlex.split(x) for x in g["runs"]]


def bar_up(bar_t: float) -> float:
    """The bar rounded up to two decimals: what a protocol writes for the luck gate."""
    return math.ceil(bar_t * 100 - 1e-6) / 100


def check_gates(g, bar_t: float, folder: Path | None = None) -> list[str]:
    """Every problem with a gates.json, each naming its field. Empty when it is valid. With `folder`, each "runs"
    script must exist there."""
    if not isinstance(g, dict):
        return ["gates.json: the top level must be a JSON object"]
    errs, names = [], []
    kind = g.get("kind")
    if kind not in WORDS:
        errs.append(f'gates.json "kind": must be "screen" or "measurement", not {kind!r}')
    if not isinstance(g.get("unit"), str) or not g["unit"].strip():
        errs.append('gates.json "unit": must name the independent unit that t counts, e.g. "target date"')
    runs = g.get("runs")
    if not isinstance(runs, list) or not runs or not all(isinstance(x, str) for x in runs):
        errs.append('gates.json "runs": must be a non-empty list of command lines, in order, '
                    'e.g. ["screen.py perps", "screen.py sim"]')
    else:
        for i, x in enumerate(runs):
            try:
                argv = shlex.split(x)
            except ValueError as ex:
                errs.append(f'gates.json "runs"[{i}]: {x!r} cannot be parsed ({ex})')
                continue
            s = argv[0] if argv else ""
            if not re.fullmatch(r"[^/\\]+\.py", s) or s.startswith("probe"):
                errs.append(f'gates.json "runs"[{i}]: {x!r} must start with a top-level script name that does not '
                            "start with probe")
            elif folder is not None and not (folder / s).is_file():
                errs.append(f'gates.json "runs"[{i}]: {s} does not exist in screens/{folder.name}/')
    for part in ("void", "pass"):
        conds = g.get(part)
        if not isinstance(conds, list) or not conds:
            errs.append(f'gates.json "{part}": must be a non-empty list of conditions')
            continue
        for i, x in enumerate(conds):
            where = f'gates.json "{part}"[{i}]'
            if not isinstance(x, dict):
                errs.append(f"{where}: must be an object with metric, op and value")
                continue
            if part == "pass" or "name" in x:
                n = x.get("name")
                if isinstance(n, str) and NAME_RE.match(n):
                    names.append(n)
                else:
                    errs.append(f'{where} "name": must match {NAME_RE.pattern}, not {n!r}')
            if not isinstance(x.get("metric"), str) or not NAME_RE.match(x["metric"]):
                errs.append(f'{where} "metric": must match {NAME_RE.pattern}, not {x.get("metric")!r}')
            if x.get("op") not in OPS:
                errs.append(f'{where} "op": must be one of {" ".join(OPS)}, not {x.get("op")!r}')
            if not finite(x.get("value")):
                errs.append(f'{where} "value": must be a finite number, not {x.get("value")!r}')
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        errs.append(f"gates.json gate names must be unique: {', '.join(dup)} repeat")
    void = [x for x in g.get("void") if isinstance(x, dict)] if isinstance(g.get("void"), list) else []
    passes = [x for x in g.get("pass") if isinstance(x, dict)] if isinstance(g.get("pass"), list) else []
    if not any(x.get("metric") == "units" and x.get("op") == "<" and finite(x.get("value"))
               and x["value"] >= MIN_VOID_UNITS for x in void):
        errs.append(f'gates.json "void": needs {{"metric": "units", "op": "<", "value": N}} with N >= {MIN_VOID_UNITS}')
    taken = {x.get("metric") for x in passes} | set(CHARTER_METRICS)
    for i, x in enumerate(g.get("void") if isinstance(g.get("void"), list) else []):
        if isinstance(x, dict) and x.get("metric") in taken:
            errs.append(f'gates.json "void"[{i}] "metric": {x["metric"]!r} is used by a pass gate or the charter bar; '
                        "a void condition must never turn a FAIL into a VOID")
    if kind == "screen":
        gates = {x.get("name"): x for x in passes}
        for name, (metric, op, floor) in FLOORS.items():
            x = gates.get(name)
            if x is None:
                errs.append(f'gates.json "pass": a screen needs the gate "{name}" (charter bar)')
                continue
            if x.get("metric") != metric:
                errs.append(f'gates.json "pass" gate "{name}" "metric": must be "{metric}", not {x.get("metric")!r}')
            if x.get("op") != op:
                errs.append(f'gates.json "pass" gate "{name}" "op": must be "{op}", not {x.get("op")!r}')
            if not finite(x.get("value")):
                continue
            if name == "luck" and x["value"] < bar_t - BAR_EPS:
                errs.append(f'gates.json "pass" gate "luck" "value": {x["value"]} is below the screen bar t '
                            f"{bar_t:.4f} for this S; write {bar_up(bar_t):.2f} (the bar rounded up to two decimals)")
            elif name != "luck" and x["value"] < floor:
                errs.append(f'gates.json "pass" gate "{name}" "value": {x["value"]} is below the charter floor {floor}')
    return errs


# ---------- git ----------

def git_cmd(root: Path, *a: str, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run([GIT, *a], cwd=root, capture_output=True, text=text, timeout=120)


def in_checkout(root: Path) -> bool:
    """git is installed and root lies inside a git work tree."""
    if not shutil.which(GIT):
        return False
    try:
        return git_cmd(root, "rev-parse", "--is-inside-work-tree").stdout.strip() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def committed_bytes(root: Path, rel: str, sha: str) -> bytes | None:
    """The HEAD version of rel (relative to root) if its sha256 is `sha`, else None."""
    try:
        r = git_cmd(root, "show", f"HEAD:./{rel}", text=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 and hashlib.sha256(r.stdout).hexdigest() == sha else None


def commit(root: Path, paths: list[str], message: list[str]) -> tuple[str | None, str]:
    """Commit exactly `paths` (relative to root) as lab-bot; every other change, staged or not, stays as it was.
    Returns (sha, "") or (None, why). On a failure it unstages what it staged, so the index is never half-done."""
    if not shutil.which(GIT):
        return None, f"'{GIT}' is not installed"

    def git(*a: str) -> subprocess.CompletedProcess:
        return git_cmd(root, *a)

    try:
        if git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
            return None, "the folder is not a git checkout"
        paths = [p for p in paths if (root / p).exists() or git("ls-files", "--", p).stdout.strip()]
        before = set(git("diff", "--cached", "--name-only", "--relative").stdout.splitlines())
    except (OSError, subprocess.SubprocessError) as ex:
        return None, f"{ex!r}"
    try:
        r = git("add", "-A", "--", *paths)
        if r.returncode:
            raise RuntimeError(f"git add failed: {r.stderr.strip()[:300]}")
        r = git(*BOT, "commit", "-q", *[x for m in message for x in ("-m", m)], "--", *paths)
        if r.returncode:
            raise RuntimeError(f"git commit failed: {(r.stderr or r.stdout).strip()[:300]}")
        return git("rev-parse", "HEAD").stdout.strip(), ""
    except (RuntimeError, OSError, subprocess.SubprocessError) as ex:
        try:
            git("reset", "-q", "--", *[p for p in paths if p not in before])
        except (OSError, subprocess.SubprocessError):
            pass
        return None, str(ex)


# ---------- frozen copies and fix diffs ----------

def snapshot(d: Path, cur: dict, prev: dict) -> None:
    """Copy the frozen files to .frozen/<path> (the next fix diffs against these; the observer reads them without git)
    and remove copies of files that are no longer frozen."""
    for n, h in cur.items():
        dst = d / ".frozen" / n
        if not dst.is_file() or c.sha256(dst) != h:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(d / n, dst)
    for n in set(prev) - set(cur):
        (d / ".frozen" / n).unlink(missing_ok=True)


def frozen_bytes(root: Path, name: str, n: str, sha: str) -> bytes | None:
    """The previously frozen text of n: the .frozen/ copy when its sha256 matches; git HEAD (hash-checked) only when
    the copy is missing; None when neither holds it."""
    p = root / "screens" / name / ".frozen" / n
    if p.is_file():
        b = p.read_bytes()
        return b if hashlib.sha256(b).hexdigest() == sha else None
    return committed_bytes(root, f"screens/{name}/{n}", sha) if in_checkout(root) else None


def fix_diffs(root: Path, name: str, line: dict, prev: dict) -> tuple[list[str], list[str]]:
    """Write fixes/<YYYYMMDD-HHMMSS>-<script>.diff for each script a fix changed: the reason, both sha256 and the
    unified diff from the frozen text (added: from empty; removed: to empty). The observer reads only files, never
    git, so these diffs are how it checks that a fix changed no number or rule the protocol states.
    Returns (diff paths relative to the folder, warnings)."""
    d, cur = root / "screens" / name, line["files"]
    stamp = line["at"].replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
    reason = " ".join(line["reason"].split())
    out, warns = [], []
    for n in line["changed"]:
        old_sha, new_sha = prev.get(n), cur.get(n)
        old = b"" if old_sha is None else frozen_bytes(root, name, n, old_sha)
        if old is None:
            warns.append(f"no fix diff for {n}: neither .frozen/{n} nor git HEAD holds its frozen text "
                         f"(sha256 {old_sha[:12]})")
            continue
        new = (d / n).read_bytes() if new_sha else b""
        body = difflib.unified_diff(old.decode(errors="replace").splitlines(), new.decode(errors="replace").splitlines(),
                                    f"a/{n}", f"b/{n}", lineterm="")
        text = [f"# reason: {reason}", f"# old sha256: {old_sha or 'none (script added)'}",
                f"# new sha256: {new_sha or 'none (script removed)'}", *body]
        flat = n.replace("/", "__")
        p, i = d / "fixes" / f"{stamp}-{flat}.diff", 2
        while p.exists():                                   # two fixes in one second must not overwrite each other
            p, i = d / "fixes" / f"{stamp}-{flat}-{i}.diff", i + 1
        p.parent.mkdir(exist_ok=True)
        p.write_text("\n".join(text) + "\n")
        out.append(p.relative_to(d).as_posix())
    return out, warns


# ---------- commands ----------

def freeze(root: Path, folder: str, *, s: int, bar_t: float, fix: str | None = None) -> dict:
    """First freeze (fix None) or a bug-fix record. Appends the ledger line, then commits the frozen files, their
    .frozen/ copies, any fix diffs and the ledger as lab-bot. Returns {"line", "commit", "warning", "runs"}.
    Raises ScreenError on a refusal."""
    name, d = folder_path(root, folder)
    not_notes(name, "--freeze-screen")
    if not gated(name):
        raise ScreenError(f"{name} is dated before {FREEZE_FROM}: older folders are replay-only and take no freeze. "
                          f"A new screen goes in a new folder dated today ({c.now():%Y-%m-%d}-<slug>)")
    if not d.is_dir():
        raise ScreenError(f"screens/{name}/ does not exist")
    rows = history(root, name)
    first = next((r for r in rows if r.get("action") == "freeze"), None)
    fix_cmd = f'{TICK} --freeze-screen {name} --fix "<what bug was fixed>"'
    warns: list[str] = []
    prev: dict = {}
    if fix is None:
        if first:
            raise ScreenError(f"screens/{name} was frozen at {first['at']}. To record a bug fix in a script: "
                              f"{fix_cmd}. A changed protocol, gates.json or input is a new screen in a new folder")
        found = [n for n in ("results.json", "VERDICT.json") if (d / n).exists()]
        if found:
            raise ScreenError(f"screens/{name} already holds {', '.join(found)}: a freeze after the results proves "
                              "nothing. Start a new folder")
        errs = []
        if not (d / "PROTOCOL.md").is_file():
            errs.append("PROTOCOL.md is missing")
        elif miss := missing_headings((d / "PROTOCOL.md").read_text()):
            errs.append(f"PROTOCOL.md lacks a ## heading containing: {', '.join(miss)}")
        g = None
        if not (d / "gates.json").is_file():
            errs.append("gates.json is missing (schema: screens/README.md)")
        else:
            try:
                g = json.loads((d / "gates.json").read_text())
            except json.JSONDecodeError as ex:
                errs.append(f"gates.json is not valid JSON: {ex}")
            else:
                errs += check_gates(g, bar_t, d)
        if errs:
            raise ScreenError(f"cannot freeze screens/{name}:\n- " + "\n- ".join(errs))
        cur = digests(d, frozen_names(d))
        line = {"folder": name, "action": "freeze", "at": c.iso(c.now()), "files": cur, "changed": [],
                "reason": None, "s": s, "bar_t": round(bar_t, 4), "kind": g["kind"]}
    else:
        reason = fix.strip()
        if not reason:
            raise ScreenError(f"--fix needs a reason: {fix_cmd}")
        if not first:
            raise ScreenError(f"screens/{name} has no freeze yet, so there is nothing to fix. Freeze it first: "
                              f"{TICK} --freeze-screen {name}")
        fixed = [n for n in first["files"] if not n.endswith(".py")]      # protocol, gates and inputs
        cur = digests(d, frozen_names(d, [n for n in fixed if n not in ("PROTOCOL.md", "gates.json")]))
        bad = [n for n in fixed if cur.get(n) != first["files"][n]]
        if bad:
            raise ScreenError(f"{', '.join(bad)} differ from the first freeze of screens/{name}: the protocol, its "
                              "gates and its inputs never change, and --fix records script bug fixes only. Restore the "
                              f"frozen text (copies in .frozen/), or start a new folder and run {TICK} --freeze-screen "
                              "<new folder>")
        prev = rows[last_index(rows, "freeze", "fix")]["files"]
        changed = sorted(n for n in set(prev) | set(cur) if prev.get(n) != cur.get(n))
        if not changed:
            raise ScreenError(f"no frozen file of screens/{name} changed since its last freeze: nothing to record")
        line = {"folder": name, "action": "fix", "at": c.iso(c.now()), "files": cur, "changed": changed,
                "reason": reason, "s": first["s"], "bar_t": first["bar_t"], "kind": first["kind"]}
        line["diffs"], warns = fix_diffs(root, name, line, prev)
    line["subject"] = f"screen {line['action']}: {name} {cur['PROTOCOL.md'][:12]}"
    snapshot(d, cur, prev)
    c.append_jsonl(root / LEDGER, line)
    every = sorted(set(cur) | set(prev))
    paths = ([f"screens/{name}/{n}" for n in every] + [f"screens/{name}/.frozen/{n}" for n in every]
             + [f"screens/{name}/{p}" for p in line.get("diffs", [])] + [LEDGER])
    sha, why = commit(root, paths, [line["subject"]] + ([line["reason"]] if fix is not None else []))
    if sha:
        c.append_jsonl(root / LEDGER, {"folder": name, "action": "commit", "for": line["action"],
                                       "subject": line["subject"], "sha_at_commit": sha, "at": c.iso(c.now())})
    else:
        warns.append(f"no git commit ({why}); the ledger line in {LEDGER} is the only evidence")
    return {"line": line, "commit": sha, "warning": "; ".join(warns) or None,
            "runs": json.loads((d / "gates.json").read_text())["runs"]}


def freeze_report(res: dict) -> str:
    ln = res["line"]
    name = ln["folder"]
    files = ", ".join(f"{n} {h[:12]}" for n, h in ln["files"].items())
    out = [f"{'frozen' if ln['action'] == 'freeze' else 'fix recorded for'} screens/{name} "
           f"(kind {ln['kind']}, S = {ln['s']}, bar t {ln['bar_t']:.4f}): {files}"]
    if ln["action"] == "fix":
        out.append(f"changed: {', '.join(ln['changed'])}; reason: {ln['reason']}; diffs: "
                   + (", ".join(f"screens/{name}/{p}" for p in ln.get("diffs", [])) or "none"))
    if res["commit"]:
        out.append(f"commit {res['commit'][:12]} \"{ln['subject']}\"")
    if res["warning"]:
        out.append(f"WARNING: {res['warning']}")
    out.append("next, in this order: " + "; ".join(f"{TICK} --run screens {name}/{r}" for r in res["runs"])
               + f"; then {TICK} --screen-verdict {name}")
    return "\n".join(out)


def verdict_state(rows: list[dict]) -> tuple[int | None, bool]:
    """(index of the folder's last verdict line or None, whether the folder is open). Open: no verdict yet, or a fix
    after the last verdict changed a file that was frozen when it was written. A fix that only adds exploration
    scripts does not reopen a verdict."""
    vi = last_index(rows, "verdict")
    if vi is None:
        return None, True
    j = max((k for k in range(vi) if rows[k].get("action") in ("freeze", "fix")), default=None)
    then = set(rows[j]["files"]) if j is not None else set()
    return vi, any(r.get("action") == "fix" and then & set(r.get("changed", [])) for r in rows[vi + 1:])


_STARTED: dict[str, dict] = {}    # script path -> its hash and results.json's state when run_gate let it start


def _start(d: Path, script: Path, name: str) -> str:
    res = d / "results.json"
    st = res.stat() if res.is_file() else None
    _STARTED[str(script.resolve())] = {"script_sha256": c.sha256(script) if script.is_file() else None,
                                       "results_before": c.sha256(res) if st else None,
                                       "mtime_ns": st.st_mtime_ns if st else None}
    return name


def replay_refusal(root: Path, rel: str) -> str | None:
    """Why a script in an old folder may not run, or None. Old folders are replay-only: lab/screens-old.json must list
    the script (rel, relative to root) with its current sha256. No git: the save step commits screens/ every tick, so
    "unchanged from HEAD" would hold for any edit after one tick."""
    p = root / OLD_MANIFEST
    if not p.is_file():
        return (f"cannot be checked: {OLD_MANIFEST} is missing, so no script in an old folder may run (a human "
                "restores it from git)")
    try:
        files = json.loads(p.read_text())["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return f"cannot be checked: {OLD_MANIFEST} is unreadable (a human restores it from git)"
    if rel not in files:
        return f"is not in {OLD_MANIFEST}, the list of past screen scripts"
    if not (root / rel).is_file() or c.sha256(root / rel) != files[rel]:
        return f"differs from its version recorded in {OLD_MANIFEST}"
    return None


def run_gate(root: Path, script: Path, args: list[str] | None = None) -> str | None:
    """Before `--run screens <folder>/<script> [args]`: the folder name when the run is logged (folders dated FREEZE_FROM
    or later, notes folders included), None for older folders. Raises ScreenError when the script may not run.
    `args` are the script's arguments (None counts as none): until the verdict, a non-probe script runs only as one
    of the command lines in gates.json "runs"."""
    base = (root / "screens").resolve()
    rel = script.resolve().relative_to(base)
    if len(rel.parts) < 2 or not FOLDER_RE.match(rel.parts[0]):
        raise ScreenError(f"screens/{rel} is not inside a screen folder: scripts live in "
                          "screens/<YYYY-MM-DD>-<slug>/")
    name, today = rel.parts[0], f"{c.now():%Y-%m-%d}"
    if not gated(name):
        why = replay_refusal(root, (Path("screens") / rel).as_posix())
        if why:
            raise ScreenError(f"screens/{rel} {why}. Old screen folders (dated before {FREEZE_FROM}) are replay-only: "
                              "only a past script, unchanged, may run there. New work goes in a new folder dated "
                              f"today: a screen with a freeze ({today}-<slug>) or a notes folder ({today}-notes-<slug>)")
        return None
    d = base / name
    if is_notes(name):
        return _start(d, script, name)
    sub = Path(*rel.parts[1:]).as_posix()
    if rel.parts[1] in ("fixes", ".frozen"):
        raise ScreenError(f"screens/{rel}: {rel.parts[1]}/ holds the harness's records, not scripts to run")
    probe = script.name.startswith("probe")
    fix_cmd = f'{TICK} --freeze-screen {name} --fix "<what bug was fixed>"'
    rows = history(root, name)
    i = last_index(rows, "freeze", "fix")
    if i is None:
        if probe:
            return _start(d, script, name)
        raise ScreenError(f"screens/{name} has no freeze; before it only probe*.py may run (coverage only). "
                          f"Freeze the protocol first: {TICK} --freeze-screen {name}")
    files = rows[i]["files"]
    problems = []
    for n, h in files.items():
        if not n.endswith(".py") and (c.sha256(d / n) if (d / n).is_file() else None) != h:
            problems.append(f"{n} differs from its frozen version. The protocol, its gates and its inputs never "
                            f"change: restore it from .frozen/{n}, or start a new folder and run "
                            f"{TICK} --freeze-screen <new folder>")
    now, was = set(script_names(d)), {n for n in files if n.endswith(".py")}
    for n in sorted(now | was):
        if n not in was:
            problems.append(f"{n} is new since the last freeze. If it belongs to the screen: {fix_cmd}")
        elif n not in now:
            problems.append(f"{n} is missing since the last freeze. Restore it from .frozen/{n}, or record its "
                            f"removal: {fix_cmd}")
        elif c.sha256(d / n) != files[n]:
            problems.append(f"{n} changed since the last freeze. If this is a bug fix: {fix_cmd}")
    if problems:
        raise ScreenError(f"screens/{rel} may not run:\n- " + "\n- ".join(problems))
    if sub not in files:
        raise ScreenError(f"screens/{rel} is not a frozen script: scripts under work/ are never frozen and cannot run "
                          "in a screen folder")
    if not probe and verdict_state(rows)[1]:
        g = json.loads((d / "gates.json").read_text())
        if [sub, *(args or [])] not in parse_runs(g):
            raise ScreenError(f"screens/{rel} {shlex.join(args or [])}".rstrip() + " may not run: until the verdict a "
                              'non-probe script runs only as one of the command lines frozen in gates.json "runs": '
                              + "; ".join(g["runs"]) + ". Probes run with any arguments; after the verdict any frozen "
                              "script does")
    return _start(d, script, name)


def log_run(root: Path, name: str, script: Path, args: list[str], at: str, code: int | None, seconds: float,
            error: str | None = None) -> None:
    """After `--run screens` in a gated or notes folder. script_sha256 and results_before are taken when run_gate let
    the script start (tick.py calls run_gate, then the script, then this); without that record, the script's hash now
    and an unknown results_before. wrote_results: results.json exists after the run and was created, changed, or
    rewritten (its mtime moved) during it. The verdict accepts only results.json written this way."""
    d = root / "screens" / name
    res = d / "results.json"
    key = str(script.resolve())
    s0 = _STARTED.pop(key, None) or {"script_sha256": c.sha256(script) if script.is_file() else None,
                                     "results_before": None, "mtime_ns": None}
    st = res.stat() if res.is_file() else None
    after = c.sha256(res) if st else None
    wrote = after is not None and (after != s0["results_before"] or st.st_mtime_ns != s0["mtime_ns"])
    row = {"folder": name, "action": "run", "script": script.resolve().relative_to(d.resolve()).as_posix(),
           "args": list(args), "at": at, "exit": code, "seconds": round(seconds, 1),
           "script_sha256": s0["script_sha256"], "results_before": s0["results_before"], "results_after": after,
           "wrote_results": wrote}
    if error:
        row["error"] = error
    c.append_jsonl(root / LEDGER, row)


def pair(a: float, b: float) -> tuple[str, str]:
    """Format a number and its threshold with as many decimals as it takes to show that they differ, so a failed gate
    never reads like "t 2.62 < 2.62". Integers print as integers."""
    def f(x: float, n: int) -> str:
        return str(int(x)) if float(x).is_integer() and abs(x) < 1e15 else f"{x:.{n}f}"
    for n in range(2, 13):
        sa, sb = f(a, n), f(b, n)
        if a == b or float(sa) != float(sb):
            return sa, sb
    return repr(a), repr(b)


def describe(x: dict, v: float, op: str) -> str:
    sv, sx = pair(v, x["value"])
    return f"{x['metric']} {sv} {op} {sx}"


def verdict(root: Path, folder: str) -> dict:
    """VOID if any void condition holds, else PASS (GO) if every pass gate holds, else FAIL (NO-GO). Writes VERDICT.json
    and a ledger line; returns the VERDICT.json content. Raises ScreenError when no verdict may be written."""
    name, d = folder_path(root, folder)
    not_notes(name, "--screen-verdict")
    rows = history(root, name)
    first = next((r for r in rows if r.get("action") == "freeze"), None)
    if not first:
        raise ScreenError(f"screens/{name} has no freeze, so its verdict cannot be computed: "
                          f"{TICK} --freeze-screen {name} comes before any data run")
    out_p = d / "VERDICT.json"
    vi, open_ = verdict_state(rows)
    if vi is None and out_p.exists():
        raise ScreenError(f"screens/{name}/VERDICT.json exists but {LEDGER} has no verdict for it: it was not written "
                          "by the harness. Ask a human to remove it")
    if not open_:
        raise ScreenError(f"screens/{name} has its verdict {rows[vi]['verdict']} from {rows[vi]['at']}, and a verdict "
                          "is final. Only a later --fix that changes a file frozen at that verdict allows a new one; "
                          "adding exploration scripts does not")
    i = last_index(rows, "freeze", "fix")
    files = rows[i]["files"]
    cur = digests(d, files)
    bad = [n for n in files if cur[n] != files[n]]
    if bad:
        raise ScreenError(f"frozen files of screens/{name} changed since the last freeze: {', '.join(bad)}. Restore "
                          f'them, or record a script bug fix with {TICK} --freeze-screen {name} --fix "..." and rerun')
    res = d / "results.json"
    if not res.is_file():
        raise ScreenError(f"screens/{name}/results.json does not exist: run the frozen scripts first")
    rsha = c.sha256(res)
    g = json.loads((d / "gates.json").read_text())
    argvs = parse_runs(g)

    def ok_runs(argv: list[str]) -> list[dict]:
        return [r for r in rows[i + 1:] if r.get("action") == "run" and r.get("exit") == 0
                and [r.get("script"), *r.get("args", [])] == argv]

    last_cmd, rerun = g["runs"][-1], f"{TICK} --run screens {name}/{g['runs'][-1]}"
    done = ok_runs(argvs[-1])
    if not done:
        raise ScreenError(f'the last command in gates.json "runs", "{last_cmd}", has no successful run since the last '
                          f"freeze or fix. Run it: {rerun}")
    lr = done[-1]
    if not lr.get("wrote_results") or lr.get("results_after") != rsha:
        why = "it did not write results.json" if not lr.get("wrote_results") else "results.json changed after it"
        raise ScreenError(f'results.json is not what the latest successful run of "{last_cmd}" wrote ({why}). '
                          f"Rerun it: {rerun}")
    try:
        data = json.loads(res.read_text())
    except json.JSONDecodeError as ex:
        raise ScreenError(f"results.json is not valid JSON: {ex}") from None
    metrics = data.get("metrics") if isinstance(data, dict) else None
    if not isinstance(metrics, dict):
        raise ScreenError('results.json has no top-level "metrics" object')
    used = list(dict.fromkeys(x["metric"] for x in g["void"] + g["pass"]))
    missing = [m for m in used if not finite(metrics.get(m))]
    if missing:
        raise ScreenError(f'results.json "metrics" has no finite number for: {", ".join(missing)}. '
                          "The screen is unfinished; that is not a verdict")

    def holds(x: dict) -> bool:
        return OPS[x["op"]](metrics[x["metric"]], x["value"])

    void_because = [describe(x, metrics[x["metric"]], x["op"]) for x in g["void"] if holds(x)]
    failed = [] if void_because else [x["name"] for x in g["pass"] if not holds(x)]
    word = "VOID" if void_because else WORDS[g["kind"]][bool(failed)]
    subject = next((r.get("subject") for r in rows if r.get("action") == "commit" and r.get("for") == "freeze"), None)
    out = {"folder": name, "kind": g["kind"], "verdict": word, "failed": failed, "void_because": void_because,
           "metrics": {m: metrics[m] for m in used}, "gates": g, "protocol_sha256": cur["PROTOCOL.md"],
           "gates_sha256": cur["gates.json"], "results_sha256": rsha,
           "results_run": {"at": lr.get("at"), "script": lr.get("script"), "args": lr.get("args", [])},
           "runs": [{"command": x, "ok_runs": len(ok_runs(a))} for x, a in zip(g["runs"], argvs)],
           "s": first["s"], "bar_t": first["bar_t"], "frozen_at": first["at"], "freeze_commit_subject": subject,
           "at": c.iso(c.now())}
    if vi is not None:
        out["supersedes"] = rows[vi]["at"]
    c.write_json(out_p, out)
    c.append_jsonl(root / LEDGER, {"folder": name, "action": "verdict", "at": out["at"], "verdict": word,
                                   "failed": failed, "void_because": void_because, "results_sha256": rsha,
                                   **({"supersedes": out["supersedes"]} if vi is not None else {})})
    return out


def verdict_line(v: dict) -> str:
    """One line: the verdict and the gates behind it, e.g. "FAIL: luck t 2.38 < 2.60"."""
    m, g = v["metrics"], v["gates"]
    if v["verdict"] == "VOID":
        why = v["void_because"]
    elif v["failed"]:
        why = [f"{x['name']} {describe(x, m[x['metric']], NOT[x['op']])}" for x in g["pass"] if x["name"] in v["failed"]]
    else:
        why = [f"{x['name']} {describe(x, m[x['metric']], x['op'])}" for x in g["pass"]]
    return f"{v['verdict']}: " + "; ".join(why)


def frozen_no_verdict(root: Path) -> list[str]:
    """Folders with a freeze and no verdict yet, in the order they were frozen (for `tick.py --status`)."""
    rows = ledger(root)
    frozen = list(dict.fromkeys(r.get("folder") for r in rows if r.get("action") == "freeze"))
    done = {r.get("folder") for r in rows if r.get("action") == "verdict"}
    return [f for f in frozen if f not in done]


def pending_screen_count(root: Path) -> int:
    """Screens in flight: folders with a freeze of kind "screen" and no verdict yet. S at a freeze counts them, so two
    screens frozen before either has its strategies row do not share one bar."""
    rows = ledger(root)
    kinds = {r.get("folder"): r.get("kind") for r in rows if r.get("action") == "freeze"}
    done = {r.get("folder") for r in rows if r.get("action") == "verdict"}
    return sum(1 for f, k in kinds.items() if k == "screen" and f not in done)


# ---------- the replay manifest of old folders ----------

def old_folders(root: Path) -> list[Path]:
    base = root / "screens"
    return sorted(p for p in base.iterdir() if p.is_dir() and FOLDER_RE.match(p.name) and not gated(p.name)) \
        if base.is_dir() else []


def old_manifest(root: Path) -> dict:
    """{"generated", "freeze_from", "files": {"screens/<folder>/<path>.py": sha256}} for every *.py, at any depth, in a
    folder dated before FREEZE_FROM."""
    files = {p.relative_to(root).as_posix(): c.sha256(p)
             for f in old_folders(root) for p in sorted(f.rglob("*.py")) if p.is_file()}
    return {"generated": c.iso(c.now()), "freeze_from": FREEZE_FROM, "files": files}


def write_old_manifest(root: Path) -> dict:
    """Write lab/screens-old.json once. Refuses if it exists, if git cannot vouch for the tree, or if any script in an
    old folder is untracked or differs from HEAD (the manifest must record committed history, nothing newer)."""
    p = root / OLD_MANIFEST
    if p.exists():
        raise ScreenError(f"{OLD_MANIFEST} exists; it is written once and never regenerated")
    if not in_checkout(root):
        raise ScreenError("not a git checkout: cannot verify that the old folders equal HEAD")
    olds = [f.relative_to(root).as_posix() for f in old_folders(root)]
    if olds:
        r = git_cmd(root, "status", "--porcelain", "--untracked-files=all", "--", *olds)
        dirty = [x for x in r.stdout.splitlines() if x.rstrip().endswith(".py")]
        if r.returncode or dirty:
            raise ScreenError("scripts in old folders are untracked or differ from HEAD: "
                              + (", ".join(dirty) or r.stderr.strip()))
    m = old_manifest(root)
    c.write_json(p, m)
    return m


if __name__ == "__main__":   # one-off: .venv/bin/python -I lab/screens.py --write-old-manifest
    if sys.argv[1:] != ["--write-old-manifest"]:
        raise SystemExit("usage: .venv/bin/python -I lab/screens.py --write-old-manifest   (once; refuses if it exists)")
    try:
        _m = write_old_manifest(c.ROOT)
    except ScreenError as _ex:
        raise SystemExit(f"refused: {_ex}")
    print(f"wrote {OLD_MANIFEST}: {len(_m['files'])} scripts in folders dated before {FREEZE_FROM}")
