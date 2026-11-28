# Proposal: keyless data fetched from Daniel's Mac

**Built and running since 2026-11-29** (Daniel: «Собирай данные с мака»): `lab/macfetch.py`, list `lab/macfetch.json`, reader `lab/mac.py`, installer `lab/macfetch_install.sh`. Differences from the plan below: the job runs a fixed copy of the fetcher installed outside the repo, so pushed code never runs on the Mac; it calls only binance.com and bybit.com; it stores one gzipped file per slot; and the tick warns only when a live experiment depends on a stale entry, because the Mac sleeps every night.

**Original status (2026-11-22).** This is a plan only. The charter's hard rule 2 still says "reachable from GitHub's US runners". Only
Daniel changes `lab/CHARTER.md`, so this waits for him. Item 4 of the outside review (Gemini Neon), relayed by his
Orchestrator session on 2026-11-22, asked for the plan to be written down before anything is built.

**Why.** Some public keyless sources block US runners:
- Binance `fapi` answers HTTP 451 (`~/agent-hub/platforms/github-actions.md`);
- Bybit answers 403;

From the Mac, which has a Ukrainian IP, they answer 200. Binance's stock perpetuals are now a main venue (screen M,
strategy 22).

**How it would run:**
1. **One launchd job** on the Mac, `com.endless.tradingbot.macfetch`, every 30 minutes, in the pattern of the arbscan
   job in `research/`.
   - It runs a fetcher script from a clean checkout of the lab repo.
   - The script reads a fixed list of keyless GET requests from `lab/macfetch.json`. Only the director edits that
     list, and each entry names the experiment that needs it.
2. **What it fetches:** public market data only, such as candles, funding and order-book snapshots.
   - No keys, no accounts, no POST requests.
   - Requests to any host outside the list are refused.
3. **Where the data go:**
   - files under `lab/macdata/<source>/<date>.jsonl`;
   - committed and pushed by the job with Daniel's existing git credentials on the Mac, at most twice an hour.
   - The runner's tick reads these files like any other repo file, and GitHub Actions stays unchanged for
     everything else.
4. **Point in time:** each record carries the Mac's fetch time.
   - An experiment may use a record only at or after that time.
   - When the Mac sleeps there are gaps. The experiment's protocol must state how it treats a gap (skip the unit),
     never fill it from later data.
5. **Failure reporting:**
   - The tick flags `[WARN]` through ntfy when the newest Mac file is more than 3 hours old.
   - An experiment that depends on the Mac counts missing hours against its own falsifier.
6. **Limits:**
   - The job never runs code from experiments, only the fixed fetcher.
   - It obeys each provider's rate limit at 90%, with retries and backoff.
   - Daniel can stop it with `launchctl bootout gui/$(id -u)/com.endless.tradingbot.macfetch`.

**Cost:** zero tokens. The Mac must be awake and online. It sleeps at night, so this suits hourly or daily data,
not minute-level fills.
