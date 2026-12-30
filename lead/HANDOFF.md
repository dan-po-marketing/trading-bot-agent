# Lead handoff, 2026-12-10

Written by the lead session that ran 2026-12-04 .. 12-10 (its history had grown to ~280k tokens, so every wake-up was
expensive). Daniel moved to the **Pro plan** on 2026-12-10 and approved a fresh lead session to save limits.
Read this file first; then `lead/README.md` only if you need more. Do not re-read the whole repository: that is what
burns the limit.

## Update 2026-12-23 (current lead session)
- Repo is public since 12-10 and the GitHub cron runs the tick again; `lead/tick_here.sh` is not needed.
- E6 was killed on 12-19 (futility, -$584.64 on the $500 bank; all 15 fills verified against the book record).
  Live: E4 and E5 only.
- Periodic director screens were paused until 2026-12-29, and again until **2027-01-06** (set 12-30, at the director's
  own suggestion: seven empty wakes in a row, earliest revive 01-06). Before that line, the 12-23 pause: (`screen_next_after` in `lab/state/roles.json`): the
  director itself had no idea ready before the revive dates 12-29, 12-31 and ~01-12. The weekly review (12-27),
  repairs, requests and slot-free wakes still run.
- The observer can now check fills (`tick.py --check-fills EX`) and write `experiments/*/review-*.md` (commit 33c79a5).
- The game record `lab-gamerec` never stopped recording (`/health`: 843 snaps/24h on 12-30, 45-day retention); only the
  pull into `lab/gamedata/` had stopped on 12-10. New `EXPORT_KEY` set 12-30 (any older copy, e.g. on the Mac, is void),
  key in `~/.lab-keys/gamerec_key`; pull with `GAMEREC_KEY="$(cat ~/.lab-keys/gamerec_key)" .venv/bin/python -m lab.gamepull`.
  The daily check runs it.
- Daily check: scheduled task `trig_01Fq1so5Vgi3HBB4mgcuYVYm` (18:37 UTC) wakes this lead session; about one wake in
  three arrives a day late.

## How Daniel wants to be answered
- **Russian**, plain, short, scannable; he often reads on a phone. One compact table rather than many.
- Numbers, not epithets, for risk and results. Put every «но» up front, before the recommendation.
- Say how each figure is computed. Never round a loss into vagueness; never present an unverified number.
- Do not invite him to redirect you; carry on with what does not need his answer. Ask one clear question when a
  decision is his.

## Standing rules (his, still in force)
- Paper only. Real money, exchange keys, purchases, the Walt wallet and stopping the lab are his decisions alone.
- Never paste or ask for secrets in chat; use the secure credential form. Never touch the Worker `dano`.
- Keep his name, email and details out of requests to outside services.
- No parallel subagents without his word. Stop work when ~80% of his 5-hour limit is used (no tool reads it; be
  frugal).
- **Pro plan (12-10): optimise the limit.** Wake rarely, read little, prefer one short turn over many tool calls.
- Do not move his X session or cookies into the cloud. Agent-Reach was audited 12-07: unsafe for his main X account
  (it drives a closed-source browser with an all-sites extension and stores the session in plain text).

## Where the project stands
- Task: find how AI can make money autonomously (his words). Formal bar still on record: +20%/month, answer due
  2027-01-04. Two questions of his are open: is that bar dropped, and is the project trading-only.
- 47 screens so far, all FAIL/VOID. Recurring result: "the edge exists and equals costs".
- Live experiments (paper): **E4** (LLM early judgment, to 2027-06, −0.6%, 0 resolved), **E5** (LLM short questions,
  to 2027-01-03, +0.3%), **E6** (Polymarket daily stock Up/Down vs Binance perps at night, bank $500, to 2027-01-03:
  +$62 after 5 bets on 2 nights, all of it from one night, t 0.13 — explained to Daniel as "too early").
- Parked, may revive on new data: screen 45 (Kalshi hourly crypto 95-99¢ tick floor, +9.8%/mo, offers jumped on
  12-06..07; needs 30 new dates), screen 44 (leveraged-ETF perps at night, 17 of 30 nights).
- Due: weekly director review **12-13** (also the last day to register a stage that ends by 01-03); Q measurements
  **~12-16** and **~12-18**; lead directive 9 (do E4/E5 forecasts predict the price path) verdict **~12-17**.
- Periodic director screens are **paused until 2026-12-16** (`lab/state/roles.json` `screen_next_after`) and the
  director's effort is `high` (was `max`): the last three director runs found nothing at ~$12 each.

## X insiders test (Daniel's idea, on hold)
- Frozen protocol: `research/x-insiders/PROTOCOL.md` (pass line, blind judging before any price is read).
- Collection task for Grok Build on his Mac: `research/x-insiders/GROK_TASK.md`. He has not run it yet.
- Offered alternative: official X API, ~$50 prepaid for ~10k posts ($0.005/post read). He has not decided.
- If `accounts.json` and `posts.jsonl` appear, follow the protocol exactly.

## Infrastructure
- Repo `dan-po-marketing/trading-bot-agent`. Lab tick: `.github/workflows/agent.yml` → `lab/tick.py`.
- **GitHub Actions minutes ran out on 2026-12-09** (private repo, 2,000 min/month; reset 2027-01-01). Daniel agreed
  to make the repo **public** (unlimited minutes); he does the switch himself (this session's proxy cannot change
  repo settings). Check with `gh api repos/dan-po-marketing/trading-bot-agent --jq .visibility`.
  - Once public: GitHub runs the tick again (cron :17 and :47). Nothing to run here; verify one run succeeds
    (`gh run list -R dan-po-marketing/trading-bot-agent -L 3`, start one with
    `gh workflow run agent.yml -R dan-po-marketing/trading-bot-agent --ref main`).
  - Until then: `lead/tick_here.sh` runs one tick inside the session and pushes state. It needs the price
    recorder's second key in `~/.lab-keys/bookrec_key2`. In a new container that file is missing: make a new key,
    save it there (mode 600) and set it with
    `CLOUDFLARE_API_TOKEN=proxy-injected CLOUDFLARE_ACCOUNT_ID=8a97f45565ccc813f2b072a426525be8 npx -y wrangler secret put EXPORT_KEY2`
    in `cloud/bookrec/`. Never change `EXPORT_KEY` on `lab-bookrec`: it is the GitHub secret `BOOKREC_KEY`.
- Cloudflare Workers: `lab-bookrec` (order-book recorder, E6 depends on it), `lab-gamerec` (game-state recorder; its
  consumer E7 is dead, so pulling it with `python3 -m lab.gamepull` is optional archive work; key in
  `~/.lab-keys/gamerec_key`, or set a new `EXPORT_KEY` on that Worker), `dano` (never touch).
- Mac fetcher (launchd `macfetch`) pushes `lab/macdata/` when his Mac is on; the Mac is usually off and cannot be
  reached from cloud sessions.
- Old lead heartbeat `trig_01XS86vSJzvteiiQrG2Q7yQ1` is bound to the old session and **disabled**; leave it so.

## Suggested rhythm for the new lead
- Once a day: `git pull`, read `lab/state/summary.txt` and any new `reports/director-*.md` headline, check the last
  GitHub run. Tell Daniel only about a verdict, a failure, a registration or a decision that is his.
- Commit messages end with the attribution lines the session's system reminder gives.
