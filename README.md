# Paper lab

An autonomous research lab that looks for ways to make money on markets, on paper only. Daniel set it up on 2026-11-18, and it replaced the v1 operator/observer agent (tag `v1-final`, files in `archive/v1/`).

- **Mission and hard rules:** `lab/CHARTER.md`.
- **Process:** `lab/tick.py` runs on GitHub Actions (`.github/workflows/agent.yml`, workflow "lab"). Each run:
  - pulls the order-book record at zero tokens (`lab/bookpull.py`; the recorder is the Cloudflare Worker in `cloud/bookrec/`);
  - steps every live experiment at zero tokens;
  - wakes the observer (`lab/observer.md`) or the director (`lab/director.md`), both Opus, when something is due;
  - measures the token spend and reports it (no ceiling since 2026-12-01);
  - pushes a daily digest to Daniel's phone.
- **Knowledge:**
  - `knowledge/LEARNINGS.md`: what every experiment since Aug 2026 showed, and the method rules;
  - `knowledge/strategies.md`: one row per strategy tried;
  - `knowledge/map.md`: the director's probabilities of where money might be;
  - `knowledge/reviews/`: outside reviews of the lab (2026-12-01: why nothing passed, and what changed).
- **Experiments:** `experiments/E<n>-<slug>/`, each with:
  - `protocol.md`, frozen at registration;
  - `params.json`;
  - `exp.py`, which defines step and metrics;
  - `state/`;
  - the observer's `review-*.md`.
- **Screens:** `screens/<YYYY-MM-DD>-<slug>/`, history replays of candidate ideas. The harness freezes each one before its data run and computes its verdict (`screens/README.md`, `lab/screens.py`, ledger `lab/state/screens.jsonl`).
- **Order books:** `lab/bookdata/` (read with `lab/books.py`): Polymarket books every 5 minutes, around the clock, since 2026-12-01.
- **State:**
  - `lab/registry.json` (status of every experiment);
  - `lab/status.json` (latest metrics);
  - `lab/state/` (role schedule, token usage, budget);
  - `reports/` (director and observer reports).
- **Phone page:** every tick writes `lab/tracker.json` (plain Russian words from `knowledge/plain.json` joined with the registry, metrics and map). The workflow's last step copies it to KV key `lab` of Daniel's DANO app (`~/DANO/cloud`), which shows it as the Lab page.

## Commands

Run each command from the repo root. Make the virtualenv first with `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

```
.venv/bin/python -I lab/tick.py --status          # what is live, what is due, budget used
.venv/bin/python -I lab/tick.py --no-llm --dry-run # one tick without Claude or phone pushes
.venv/bin/python -I -m unittest discover -s lab/tests   # the harness tests (screens, order books)
.venv/bin/python -I lab/bookpull.py --reconcile    # compare the order-book record with the recorder (needs BOOKREC_KEY)
gh workflow run agent.yml -R dan-po-marketing/trading-bot-agent   # one tick on GitHub now
```

## Secrets
These are GitHub Actions secrets, never in files:
- `CLAUDE_CODE_OAUTH_TOKEN`: Daniel's subscription, for the observer and director;
- `NTFY_TOPIC`: the phone channel.
- `BOOKREC_KEY`: the read key of the order-book recorder (`cloud/bookrec/README.md` says how to rotate it). Only the tick step gets it; the tick removes it from the environment of roles and experiments.
- `CF_KV_TOKEN`: a Cloudflare API token with only "Workers KV Storage: Edit", used by the workflow's last step to update DANO's Lab page. Without it the step is skipped.

The lab uses no exchange keys.
