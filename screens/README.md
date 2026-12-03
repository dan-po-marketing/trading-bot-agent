# Development screens

A screen replays one candidate idea on point-in-time history before the idea may take a forward slot (charter, "Funnel"). A screen never counts toward any bar.

## 1. Folders: three kinds
| Kind | Name | What it is for | What runs |
|---|---|---|---|
| **Screen** | `screens/<YYYY-MM-DD>-<slug>/`, dated **2026-12-01 or later**, slug not starting with `notes-` | Testing one candidate trading rule on history. | Sections 2-8. |
| **Notes** | `screens/<YYYY-MM-DD>-notes-<slug>/`, dated **2026-12-01 or later** | Research that tests no rule: map reviews, venue surveys, data-shape exploration. | Any script, with no freeze (section 9). |
| **Old** | any folder dated **before 2026-12-01** | Past screens and notes. | Replay only: a script runs only if `lab/screens-old.json` lists it with its current content. |

- Date a new folder with today's date. The slug uses lowercase letters, digits and dashes.
- One idea per screen folder. A changed protocol, gates or input is a new screen in a new folder.
- Never put new work in an old folder, and never date a new folder before 2026-12-01. `--run` refuses any script in an old folder that `lab/screens-old.json` does not list unchanged.

## 2. What a freeze covers
| Path in the screen folder | Frozen | Notes |
|---|---|---|
| `PROTOCOL.md` | yes | `##` headings containing the words Mechanism, Data, Rules, Costs, Control, Bar and Power (whole words, any case: `## Statistics and bar` counts as Bar). Every number the rules use is written here or in an input file. |
| `gates.json` | yes | Section 3. |
| Every `*.py` at any depth, probes included | yes | Except under `work/`, `fixes/` and `.frozen/`. |
| Top-level `.json` `.yaml` `.yml` `.toml` `.csv` `.txt` files present at the freeze | yes | Inputs such as `params.json`. They never change after the freeze. Not `results.json` or `VERDICT.json`. |
| `work/` | never | Downloads and caches. Scripts under `work/` cannot run after the freeze. |
| `results.json` | no | Written by the last command in `runs` (section 5). |
| `VERDICT.json` | no | Written only by `--screen-verdict` (section 8). |
| `.frozen/`, `fixes/` | no | Written only by the harness: copies of the frozen files, and fix diffs (section 7). Never edit them. |
| `RESULT.md` | no | Your write-up. It quotes `VERDICT.json`. |

## 3. `gates.json`
```json
{"kind": "screen",
 "unit": "target date",
 "runs": ["screen.py perps", "screen.py poly", "screen.py sim"],
 "void": [{"metric": "units", "op": "<", "value": 40}],
 "pass": [{"name": "luck",    "metric": "t",                      "op": ">=", "value": 2.60},
          {"name": "stress",  "metric": "stress_pct_month",       "op": ">",  "value": 0},
          {"name": "money",   "metric": "pct_month",              "op": ">=", "value": 5.0},
          {"name": "one_bet", "metric": "pct_month_without_best", "op": ">=", "value": 2.5}]}
```
- `kind`: `"screen"` tests profit. `"measurement"` measures capacity or executability and tests no profit; its verdict words are GO / NO-GO.
- `unit`: the independent unit that `t` and `units` count.
- `runs`: the exact command lines that produce the result, in order: a top-level script that does not start with `probe`, then its arguments. The **last** one writes `results.json`. Until the verdict, a non-probe script runs only as exactly one of these lines.
- `void`: conditions. The screen is VOID if any one holds. It must include `{"metric": "units", "op": "<", "value": N}` with N at least 30. A void condition may not use `t`, `pct_month`, `stress_pct_month`, `pct_month_without_best`, or any metric a `pass` gate uses (a void must never turn a FAIL into a VOID).
- `pass`: named gates. The screen passes only if every one holds.
- `op` is one of `<`, `<=`, `>`, `>=`. `value` is a finite number. `metric` and `name` match `^[a-z][a-z0-9_]*$`. Names are unique.
- A `"screen"` needs exactly these four gates, each at least as strict as the charter's bar:

  | name | metric | op | value at least |
  |---|---|---|---|
  | `luck` | `t` | `>=` | the screen bar for this S **rounded up** to two decimals (bar 2.6207 -> write 2.63). The refusal names the number to write. |
  | `stress` | `stress_pct_month` | `>` | 0 |
  | `money` | `pct_month` | `>=` | 5.0 |
  | `one_bet` | `pct_month_without_best` | `>=` | 2.5 |

  Extra gates are allowed.
- A `"measurement"` needs at least one pass gate, with any names.
- A protocol may be stricter than these floors, never looser. `--freeze-screen` refuses a `gates.json` that breaks any rule and lists every problem.

## 4. Standard metric names
- `units`: independent units with a position, counted in the `unit` of `gates.json`.
- `t`: the t-statistic of the strategy against its control, over those units.
- `pct_month`: net return on the bank per month at primary costs, **in percent** (5.0 means +5% a month; 0.05 would fail the money gate). The bank is the cap on the capital at work at one moment that `PROTOCOL.md` sets (charter, "Pass", condition 1), never a habitual $1,000. Also write `usd_month` (profit in dollars a month) and `bank_usd` as extras.
- `stress_pct_month`: the same at stress costs, in percent.
- `pct_month_without_best`: the lowest `pct_month` after removing the single best unit, coin or event cluster (each exclusion the protocol names), in percent.
- Any other name matching the pattern is allowed as an extra. The verdict ignores metrics that no gate uses.

## 5. `results.json`
```json
{"metrics": {"units": 100, "t": 2.38, "pct_month": 14.8, "stress_pct_month": 12.8, "pct_month_without_best": 11.8},
 "anything_else": "..."}
```
- A top-level `"metrics"` object holds a finite number (not null, not text) for every metric named in `gates.json`. A missing one means the screen is unfinished: `--screen-verdict` refuses.
- The verdict accepts `results.json` only if the latest successful run (exit 0) of the last command in `runs`, since the latest freeze or fix, wrote it and nothing changed it afterwards. Results written by hand, by a probe or by any other command are refused; rerun the last command.
- Probes and exploration scripts never write `results.json`; they write their own files.

## 6. Commands for a screen, in order (from the repo root)
1. **Probes (optional, before the freeze).** `.venv/bin/python -I lab/tick.py --run screens <folder>/probe_<what>.py [args]`
   - Before the freeze only `probe*.py` may run.
   - A probe reads coverage only: counts, rules text, listing times. Never prices, midpoints, trades or outcomes.
   - A probe writes its output under `work/`. It never writes `results.json`; the freeze refuses a folder that holds one.
2. **Freeze.** Write `PROTOCOL.md`, `gates.json`, the inputs and the scripts, then: `.venv/bin/python -I lab/tick.py --freeze-screen <folder>`
   - It checks the headings and `gates.json`, records the sha256 of every frozen file, S and the bar in `lab/state/screens.jsonl`, copies the frozen files to `.frozen/`, and makes a git commit of its own, `screen freeze: <folder> <12 hex of PROTOCOL.md>`. You cannot commit yourself; this command does it.
   - It refuses a folder that already holds `results.json` or `VERDICT.json`, and a second freeze of the same folder.
3. **Run, exactly as `runs` says, in order.** `.venv/bin/python -I lab/tick.py --run screens <folder>/<command line from runs>`
   - Every run is refused while any frozen file differs, or any `*.py` was added or removed (outside `work/`). The refusal names each file and the command that fixes it.
   - After the freeze, probes are frozen like any script (an edit needs `--fix`) but run with any arguments.
   - Every run is logged: exit code, the script's sha256, and `results.json` before and after.
4. **Verdict.** `.venv/bin/python -I lab/tick.py --screen-verdict <folder>`
   - The rule: VOID if any `void` condition holds; else PASS (GO) if every `pass` gate holds; else FAIL (NO-GO).
   - It writes `VERDICT.json` and prints one line, e.g. `FAIL: luck t 2.38 < 2.60`.
5. **After the verdict:** any frozen script runs with any arguments (exploration). A new exploration script needs `--fix` first (section 7).

## 7. `--fix`: a bug fix in a script
`.venv/bin/python -I lab/tick.py --freeze-screen <folder> --fix "<what bug was fixed>"`
- **Use it** after you edit, add or remove a script: a bug fix (the code did not do what `PROTOCOL.md` says), or a new exploration script after the verdict.
- **Never use it** to change a rule, a parameter or a threshold. It refuses any change to `PROTOCOL.md`, `gates.json` or an input file: that is a new screen in a new folder.
- **It refuses** before the first freeze, when nothing changed, and without a reason.
- **It writes a diff per changed script** to `fixes/<YYYYMMDD-HHMMSS>-<script>.diff` (the reason, both hashes, the unified diff against the copy in `.frozen/`) and commits it; the observer reads these diffs to check that a fix changed no number or rule the protocol states.
- After any fix made before the verdict, or one that reopens it, rerun every command in `runs`, in order: the verdict counts only runs after the latest freeze or fix.

## 8. The verdict is final, and it is the primary record
- A verdict is reopened only by a later `--fix` that changes a file that was frozen when the verdict was written. A fix that only adds exploration scripts does not reopen it. Then rerun `runs` and run `--screen-verdict` again; the new `VERDICT.json` names the one it replaces (`"supersedes"`), and the ledger keeps both.
- `VERDICT.json` is the screen's primary record. `RESULT.md`, the row in `knowledge/strategies.md`, `knowledge/plain.json` and every report quote its verdict word, failed gates and numbers exactly. Never re-word, re-compute or overrule it.
- `--status` lists `screens_frozen_no_verdict`: frozen folders with no verdict yet. Finish each one, or say in your report why it stopped.

## 9. Notes folders (research that is not a screen)
- **Use a notes folder only for surveys and reviews:** map reviews, venue surveys, data-shape exploration (what fields exist, how often, how much history).
- **Run:** `.venv/bin/python -I lab/tick.py --run screens <YYYY-MM-DD>-notes-<slug>/<script>.py`. Any script runs, with no freeze, and may read prices.
- **Never replay a candidate trading rule on prices in a notes folder.** Computing what a rule would have earned, won or lost is a screen: it needs its own screen folder, a frozen protocol and gates.
- **A rule that was replayed in a notes folder can never afterwards be screened on the same data.** Its result on that data is already seen, so a screen of it there proves nothing; screen it only on data the notes run did not read.
- **A notes folder never gets a freeze, a verdict or a strategies row.** `--freeze-screen` and `--screen-verdict` refuse it.
- **Every notes run is logged** in `lab/state/screens.jsonl` (script, arguments, time, exit code, the script's sha256), and the observer audits that log.
