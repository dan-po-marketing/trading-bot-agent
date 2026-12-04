# lead/: context for the session that leads the lab

**Who this is for.** A Claude session that Daniel opens to lead the project (review the lab, decide, change its rules).
**Who must ignore it.** The lab's own roles (director, observer, the tick). Their instructions are `lab/director.md`,
`lab/observer.md` and `lab/CHARTER.md` only. Nothing in `lead/` gives a role any permission.

## Why it exists
Until 2026-12-04 the lead's context lived only on Daniel's Mac, outside this repository. It was copied here on
2026-12-04 (Daniel: «переноси все что тебе нужно») so that a cloud session can continue the work and so that the
decision records do not depend on one laptop.

## What is here
- `lead/WORKSPACE.md`: the Mac workspace's `AGENTS.md` as of 2026-12-04. It says what is running, the rules for any
  session, and what stays Daniel's alone. Its paths start at the Mac workspace folder: `agent/…` there is this
  repository's root here, and `research/…` there is `research/…` here.
- `lead/memory/`: the lead's memory files from the Mac (how Daniel wants the work done). `MEMORY.md` is the index.
- `research/` (at the repository root): the checks and reviews done outside the lab, with their scripts and small
  result files: the review of 2026-12-01, the decision of 2026-12-04 (`research/solve-2026-12-04.md`), the free
  checks of 2026-11-18.

## What was not copied
- `research/data/` on the Mac (705 MB: `favourites.sqlite3`, `arbscan.sqlite3`, fetch logs). It is the raw download
  behind checks A and B of 2026-11-18, both finished with NO. `research/favourites.py` and `research/arbscan.py`
  rebuild it from public APIs.
- Daniel's global rules (`~/agent-hub/instructions/AGENTS.md`) and the platform gotcha files
  (`~/agent-hub/platforms/*.md`). They live in his `agent-hub` repository.

## Starting as the lead in a cloud session
1. Read `lead/WORKSPACE.md`, then every file in `lead/memory/`, then `knowledge/LEARNINGS.md`, `knowledge/map.md`
   and `reports/lead-20261204.md`.
2. Install and check: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then
   `.venv/bin/python -I -m unittest discover -s lab/tests` and `.venv/bin/python -I lab/tick.py --status`.
3. Keep the rules of `lead/WORKSPACE.md`: paper only, no exchange keys, no purchases, replies to Daniel in Russian,
   plain and short.
4. The bar and the deadline changed on 2026-12-04 after `lead/WORKSPACE.md` was copied: +20% a month, and an
   answer on 2027-01-04 (`lab/CHARTER.md`, first paragraph; `reports/lead-20261204-3.md`).

## What a cloud session does not have (it runs without the Mac)
- **Other models through the Cursor app.** That route is click-only on the Mac (`lead/memory/cursor-other-models.md`).
- **The Mac fetcher** (`lab/macfetch.py`, launchd on the Mac). It stops while the Mac is closed. No live experiment
  depends on it; `lab/macfetch.json` says what each entry is for.
- **The plan-usage tool** (`mcp__ccd_session_mgmt__get_usage`) and the desktop app's other tools. If the tool is
  absent, say so instead of reporting numbers.
- **Daniel's user-level setup:** his `~/.claude/CLAUDE.md`, skills, subagents and auto memory stay on the Mac
  (code.claude.com/docs/en/cloud-environments, "What carries over from your setup"; read 2026-12-04).
- **The repository itself, unless it is attached.** The session of 2026-12-04 started with an empty folder: it added
  `dan-po-marketing/trading-bot-agent` with the `add_repo` tool and cloned it. Start the session with the
  repository selected to skip that.
- **Network: tested 2026-12-04 from the "Default" environment, which is set to unrestricted.**
  - Answered: Polymarket gamma, CLOB and Data API v2, OKX, Kalshi, Deribit, Hyperliquid, `data.binance.vision`, ntfy.
  - Refused by the site, as on GitHub's runners: Binance `api` and `fapi` (451), Bybit (403), Lighter (403).
  - If the environment is ever set back to "Limited", those calls need the domains added to its list. If a call is
    refused, say which domain was refused; do not route around it.
- **The lab's secrets.** `BOOKREC_KEY`, `NTFY_TOPIC`, `CLAUDE_CODE_OAUTH_TOKEN` and `CF_KV_TOKEN` exist only as
  GitHub Actions secrets. A cloud session cannot read the recorder directly (`lab/bookpull.py --reconcile`), cannot
  push to Daniel's phone through the lab's ntfy topic, and has no `wrangler login`.
- **Cloudflare from the cloud, since 2026-12-04.** Daniel saved a Cloudflare API token as a network secret of the
  "Default" cloud environment (host `api.cloudflare.com`; template "Edit Cloudflare Workers" plus D1). The proxy adds
  it to requests; no variable holds it. Checked that day: the token is active and lists the Worker `lab-bookrec` and
  its D1 database. For `wrangler`, set `CLOUDFLARE_API_TOKEN=proxy-injected` and
  `CLOUDFLARE_ACCOUNT_ID=8a97f45565ccc813f2b072a426525be8` for that command. The same token reaches Daniel's other
  Worker, `dano`: never touch it.
- **Second recorder `lab-gamerec`, since 2026-12-04** (`cloud/gamerec/README.md`): every minute, the score, period,
  clock and moneyline book of live NBA, NHL, NFL and college games on Polymarket, for the candidate "late-game
  leader". The lead deployed it from the cloud with the token above. Its read key is a Worker secret only; it is not
  a GitHub secret (a cloud session cannot write those), so the lab's runs cannot read it yet. A new lead session
  reads the data through the Cloudflare API (`npx wrangler d1 execute lab-gamerec --remote --command "..."`).
- **GitHub from the cloud, tested 2026-12-04:**
  - work: `git push` to `main`, `gh workflow list`, `gh workflow view`, `gh run list`, `gh run view <id> --log`;
  - refused: `gh secret list` (HTTP 403, "Access to this GitHub Actions path is not permitted through this proxy");
  - `gh workflow run agent.yml -R dan-po-marketing/trading-bot-agent --ref main` works (run 47355523745). Without
    `--ref` it fails: `gh` asks GraphQL for the default branch, and GraphQL is refused;
  - the GraphQL commands (`gh pr`, `gh issue`) are documented as refused; not tested.

## Keeping it current
The Mac copies are the originals while sessions still run there. A session that changes the workspace `AGENTS.md`,
a memory file or `research/` on the Mac copies the change here in the same piece of work.
