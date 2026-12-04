# Trading Bot: workspace context

Can Claude make money on markets autonomously? Everything is PAPER only: no real orders, no keys, no wallets.

## Start here
- **`agent/knowledge/`** is the one knowledge base. Read it before proposing anything new.
  - `LEARNINGS.md`: every result since Aug 2026, plus the method rules (pre-register, placebo, one-look hold-out, power math, costs first, filter only on what was known at entry, the harness freezes and judges, a quote not a midpoint).
  - `strategies.md`: one row per strategy tried.
  - `map.md`: the lab's current probabilities of where money might be.
  - `reviews/2026-12-01-review.md`: the review of the lab's first 43 ideas. The original, with its calculation files, is `research/review-2026-12-01.md`.
  - `reviews/2026-12-04-*.md`: an outside model's blind answer on how to reach the bar, a census of price-settled markets, and a study of which small Polymarket wallets keep earning (its scripts are in `research/solve-2026-12-04-data/earners/`). The decision built on them is `research/solve-2026-12-04.md`.
- **Gotcha files:** `~/agent-hub/platforms/{github-actions,okx,binance,polymarket,ntfy,macos-launchd,claude-code,cloudflare}.md`.

## Active
1. **The lab: `agent/`, a clone of `dan-po-marketing/trading-bot-agent`** (since 2026-11-18; `git pull` before reading).
   - **What it is.** An autonomous research lab on GitHub Actions. Mission and hard rules are in `agent/lab/CHARTER.md`. The lab's own roles never change that file. On 2026-12-01 Daniel told the reviewing session «реализуй то что считаешь нужным. Ты ведешь проект», and that session changed it; each change is dated in the charter's first paragraph.
   - **How it runs.** Every GitHub run (workflow "lab", `.github/workflows/agent.yml`; cron :17 and :47, but GitHub actually starts 3-5 runs a day) runs `lab/tick.py`:
     - pulls the order-book record at zero tokens (item 4 below);
     - steps each live experiment at zero tokens;
     - checks integrity (frozen protocol hashes);
     - wakes the Opus observer (`lab/observer.md`) at checkpoints, falsifiers, stage ends and weekly reviews;
     - wakes the Opus director (`lab/director.md`) to run one history screen (at least 6 hours apart), add one experiment at a time (a 1-day gap, at most 5 live), repair code, or review the map weekly.
   - **Rules since 2026-12-01** (after the review):
     - a stage lasts 21 to 180 days, set by its power arithmetic;
     - paper fills use recorded bid and ask quotes, never the midpoint;
     - a screen is frozen by `lab/tick.py --freeze-screen` before its data run, and `--screen-verdict` computes its verdict (how-to: `agent/screens/README.md`);
     - at its first weekly review on or after 2027-07-01 the observer records the lab's answer so far; after that no rule may be loosened.
   - **Rules since 2026-12-04** (Daniel: «5%/mo return не обсуждается, в остальном решай сам»; `agent/reports/lead-20261204.md`):
     - the bank of a protocol is the cap it sets on capital at work, never a habitual $1,000, and every result states dollars a month beside the percent;
     - a family whose arithmetic ceiling is under +5% a month is closed without another screen (only families Q and D are open with a ceiling above it);
     - unrelated history screens are paused until 2026-12-17.
   - **Rules since 2026-12-04, second change** (Daniel to a cloud lead session: «мы поднимаем планку до 20%/mo», «наш hard дедлайн - 1 месяц от сегодняшнего дня»; `agent/reports/lead-20261204-3.md`). This file was copied before it; the charter is current:
     - the money bar is +20% a month for everything registered from 2026-12-04 (E4 keeps its frozen +5%);
     - the lab records an answer against that bar on 2027-01-04; only an experiment registered by 2026-12-13 can finish a stage by then;
     - the pause on unrelated screens is lifted;
     - Daniel's answers the same day (`agent/reports/lead-20261204-4.md`): Kalshi is open to him («могу»); multi-agent Workflow runs no longer need his ask («можешь делать»); more runs and more experiments at once are allowed; he has $10,000 to invest now and could reach $50,000, and does not want the work tied to a sum; other models are not needed («нам они не нужны»). Real money stays out until he says otherwise: he asked why it would be needed while the task is to find a strategy.
   - **Spend.** No ceiling since 2026-12-01 (Daniel: «Лимиты отслеживай, но сними любые ограничения»). The tick measures the lab's spend and warns Daniel's phone when it passes 50%, 75% and 90% of the weekly limit; the warnings stop nothing. Until then the ceiling was 50%, and 30% for screens.
   - **Phone.** A daily ntfy digest, plus a summary after each role run.
   - **Experiments.** In `agent/experiments/E<n>-*/`, listed in `lab/registry.json`. E1 (funding carry on OKX) was killed by its falsifier on 2026-11-26 and E3 stopped on 11-22. Live since 2026-12-03: E4 (Claude forecasts new Polymarket questions that end 14-150 days later; stage to 2027-06-02). Built on 2026-12-04 and registered by the director's next run: E5, its twin for questions that end within 1-13 days. Two frozen measurements of strategy 41 (Polymarket stock binaries at recorded asks) report about 2026-12-17 and 2026-12-18 (`agent/screens/2026-12-02-stock-binaries-book/`, `agent/screens/2026-12-03-stock-binaries-wide/`); a GO lets the director register a forward experiment.
   - **Commands** (from `agent/`):
     - `.venv/bin/python -I lab/tick.py --status` shows what is live, what is due and the spend;
     - `.venv/bin/python -I -m unittest discover -s lab/tests` runs the harness tests;
     - `gh workflow run agent.yml -R dan-po-marketing/trading-bot-agent` runs one tick now.
   - **v1** (the operator/observer agent, VERDICT NO on 2026-11-05) is archived in `agent/archive/v1/`, tag `v1-final`.
2. **`research/`: checks and reviews done outside the lab.**
   - **Review of 2026-12-01:** `research/review-2026-12-01.md` (Claude, with Grok 4.7 and Gemini 4 Neon as outside reviewers); data in `research/review-2026-12-01-data/`.
   - **The 2026-11-18 free checks** (protocol `research/PROTOCOL-2026-11-18.md`):
     - **Check A (favourites): done.** NO, with a look-ahead caveat (LEARNINGS #11).
     - **Check B (arbitrage scan): done, NO** (`research/results/arbscan.md`, 2026-11-24). Recorded in the lab's knowledge (LEARNINGS item 11, strategies row 15), commit 25b6616. Its launchd job removed itself.
3. **Mac fetcher: running since 2026-11-29** (Daniel: «Собирай данные с мака»).
   - launchd `com.endless.tradingbot.macfetch`, every 30 min while the Mac is awake. It runs a fixed copy at `~/work/tradingbot-macfetch/macfetch.py` with its own clone and venv there; log `~/Library/Logs/TradingBotMacFetch/macfetch.log`.
   - It fetches keyless Binance/Bybit data listed in `agent/lab/macfetch.json` (the director edits it) and pushes `agent/lab/macdata/`.
   - After changing `agent/lab/macfetch.py`, rerun `bash lab/macfetch_install.sh` from `agent/`; the job never picks up pushed code by itself.
4. **Order-book recorder: running since 2026-12-01 15:35 UTC.**
   - Cloudflare Worker `lab-bookrec` in Daniel's account; code and how-to in `agent/cloud/bookrec/`. It keeps 30 days in its D1 database and records two sets of Polymarket order books (best 5 bids and asks):
     - `pm-updown`: the daily stock "Up or Down" markets, every 5 minutes, around the clock;
     - `pm-stock-hit` (since 2026-12-03 23:25 UTC): the weekly stock "hit" ladders, each market about every 20-30 minutes.
   - Each lab tick copies the new snapshots into `agent/lab/bookdata/` (`lab/bookpull.py`); experiments read them with `lab/books.py`.
   - The read key exists only as the GitHub secret `BOOKREC_KEY` and the Worker secret `EXPORT_KEY`. `agent/cloud/bookrec/README.md` says how to rotate it.
   - The running Worker needs no login. A code change needs Daniel to run `npx wrangler login` first, because that login expires within days.
5. **`widget/`: paused.**
   - Its status script stops on the lab repo and shows "v1 closed; the lab widget is not built yet".
   - launchd `com.endless.tradingbot.widget-status` still runs every 15 min.

## Rules for any session here
- **Paper only.** Never create, request or use exchange keys. Walt (Daniel's Telegram wallet MCP, walletbot.me) holds real money and is out of bounds for the lab.
- **New experiment = new protocol first.** In the lab this means `protocol.md` plus `lab/tick.py --register`, which freezes the protocol. A new screen follows `agent/screens/README.md`. Never loosen a bar after seeing results.
- **Spend is not rationed** (Daniel, 2026-12-01: «Лимиты отслеживай, но сними любые ограничения»). Check plan usage with `mcp__ccd_session_mgmt__get_usage` at the start, before a heavy step and at the end. Tell Daniel the numbers when the weekly or the 5-hour limit passes 80%, or when a run hits a limit. Multi-agent Workflow runs are allowed without asking since 2026-12-04 (Daniel: «можешь делать»).
- **Claude leads the lab** (Daniel, 2026-12-01: «Ты ведешь проект»). Decide and implement lab changes, then report what changed. Still Daniel's alone: real money, exchange keys, Walt, stopping the lab, and loosening any rule after the dated answer.
- **Daniel reads on his phone.** Reports go through ntfy. Never ask him to click. Replies are in Russian, plain and short.
- **This session can't start sessions.** It is a side session started by another session, so the app refuses `start_session`. Give Daniel a copy-paste prompt for a top-level session instead.

## Legacy (not in this folder any more)
- **Trader v2 (Aug 2026)** lives on Galantra at `/Users/galantra/Galantra/projects/trader`, run by Hermes/Noether cron. Its local copies went to the Trash on 2026-10-20. Galantra is read-only from here (`ssh galagent`); never start or stop anything there.
- **Open item for Daniel:** the Binance key on Galantra still has Spot trading enabled (`~/agent-hub/credentials/REVOKE.md` #2).
