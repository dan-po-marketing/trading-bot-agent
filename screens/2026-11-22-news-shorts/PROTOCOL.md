# Screen: short a company's perpetual after bad news about it, chosen by Claude reading the headlines (family M), v2

Written 2026-11-22 by an interactive session, before any return or score was seen.
- **Version 1** (commit 4efdd31) read SEC filings and ran two arms. It was never run.
- **Daniel's answer** reached this session through his Orchestrator session the same day, in three points:
  1. Test only what can be traded on the venues he has: Walt, Binance and Polymarket.
  2. The trigger is news, not filings. His examples: the recent story around Nvidia's chief executive, and an
     OpenAI model release that critics panned. He gave "Astra 6.2" as an illustration.
  3. Run it now.

So v2 drops version 1's broad-market arm and its SEC reading. **This file replaces version 1 and is committed
before any LLM call or price lookup for the screen.** Code: `v2/`. Changing a rule after the commit is a new
protocol.

## Hypothesis
**Claude can tell, from the first headlines, which bad news will keep pushing a company's price down for days.**
The short opens after the news is out and the price has had time to react. It earns the further drift, if any.

**Who pays:** holders who sell late, and dip buyers who misjudge how bad the news is.

**Against:**
- Strategies #12 and #13 in `knowledge/strategies.md` found the market better than Claude on public evidence.
- News about the most-watched companies is priced within minutes, and these are the companies with perpetuals.
- The examples are hindsight. A story we remember is one that moved the price. The screen therefore selects news by
  a fixed rule that never sees prices.

## What can be traded (public APIs and pages, read 2026-11-22)
**Binance USDⓈ-M futures** have 209 perpetuals on US-listed stocks and ETFs (`contractType` `TRADIFI_PERPETUAL`).
- **Source:** `GET fapi.binance.com/fapi/v1/exchangeInfo`, saved as `notes/binance_equity_perps_20261122.json`.
- **When they were listed:** from February 2026, most of them May-October. Examples: NVDA, TSLA, META, AAPL, MSFT,
  AMZN, GOOGL, ORCL, PLTR, COIN, HOOD, RKLB and SOFI.
- **Pre-IPO names:** OPENAI, listed 2026-05-26, and MOONSHOT, OURA and PREDICT, listed September-October. **OpenAI
  itself is tradable.** No proxy is needed.
- **Leverage and liquidation:** NVDA requires a 5% margin (20x at most) with 2.5% maintenance, and the liquidation
  fee is 1.5%.
- **Funding:** paid every 8 hours (`/fapi/v1/fundingInfo`), with history at `/fapi/v1/fundingRate`.
- **Trading hours:** around the clock. NVDA traded $4-137M an hour on Saturday and Sunday, 11-14 and 11-15.
- **Spread:** one tick (`bookTicker`), about 0.01-0.04%.
- **Fees:** Binance says these perpetuals carry the same fee structure as its other perpetuals
  (https://www.aap.com.au/aapreleases/cision20260108ae59114). This screen assumes the standard taker fee of 0.05%
  a side. That was not read from a fee page.
- **Reachability:** `fapi.binance.com` answers HTTP 451 to US GitHub runners
  (`~/agent-hub/platforms/github-actions.md`). `data.binance.vision` is reachable from them.

**Walt** (Telegram's wallet) trades Lighter's perpetuals, as version 1 found.
- About 41 US stocks, all of them also on Binance. The list is `notes/lighter_stock_markets_20261122.json`.
- The fee is 0.09% a side at the base tier. Maintenance margin is 6% on the 10x names. Sources are in version 1.

**Polymarket** (gamma API, tags `stocks` and `equities`):
- **What it has:**
  - daily "Up or Down" and "closes above ___" markets on about 20 large stocks;
  - company-event markets, such as an OpenAI IPO, the next Nvidia CEO, or the best AI model.
- **Liquidity:** the stock markets that closed on 11-20 traded $175-$12,769 each.
- **Not used:** they are one-day binaries in thin books, not a short that can be held for days.

**Universe** (`v2/universe.py`, frozen with this file): 161 names.
- **Included:** every single stock or pre-IPO company with a Binance or Lighter perpetual. Names come from Yahoo
  search, saved as `notes/universe_raw_20261122.json`.
- **Out:** ETFs, leveraged ETFs, the STRC preferred, and symbols Yahoo could not name (QNTX, BBX, PREDICT,
  SPCXUSD1).
- **Aliases:** each company's name without legal suffixes. A fixed override table covers names that are ordinary
  words or not how headlines name them. One example is "Arm Holdings" rather than "Arm". Visa (V) is dropped,
  because "Visa" in headlines is mostly about travel permits.
- **Point in time:** a name enters the test only from one day after its Binance listing. Prices are Binance's own.

## Data
- **News: GDELT 2.0 GKG.** One file every 15 minutes at `data.gdeltproject.org/gdeltv2/<YYYYMMDDHHMMSS>.gkg.csv.zip`,
  keyless static files on Google Cloud.
  - **Each article carries:** the headline (`PAGE_TITLE`), the outlet, the URL, a tone score and the 15-minute
    batch time.
  - **Time:** the batch time is when GDELT saw the article. A live agent reading the same files would see it then.
  - **The rejected route:** GDELT's search API answered 429 to 13 of 15 requests from the Mac on 2026-11-22, even at
    one request per 10 seconds. The raw files have no rate limit.
  - **Reachability from runners:** checked in the first step of `screen.yml`.
  - **Matching:** a headline matches a company when it contains one of the company's aliases as whole words, case
    sensitive (`v2/news_scan.py`).
- **Prices: Binance futures 5-minute candles** (`/fapi/v1/klines`). Each name's own perpetual, with QQQUSDT as the
  market.
- **Look-ahead guard:**
  - The scorer sees only headlines that GDELT had seen by the trigger time.
  - Claude Opus 5.5's training data end in June 2026, and every story is from July 2026 or later (method rule 7).
  - The news stage never reads a price.

## Stories (mechanical, `v2/detect.py`)
1. **Negative article:** a matched article whose GDELT tone is at or below the 25th percentile of all matched
   articles from the warm-up period, 2026-06-17..06-30.
2. **Trigger:** for each name, at each 15-minute batch time t, count:
   - *cur*, the outlets that ran a negative article about it in (t − 6h, t];
   - *base*, its negative articles in the 14 days before that window, divided by 56. This is the average per 6 hours.

   A story fires when cur ≥ max(4, 4 × base).
3. **One story per name per 5 days.** A trigger inside 5 days of the name's previous trigger is ignored.
4. **Entry time** = t + 15 minutes, which allows for the file to appear and for Claude to answer.
5. **Window:** entries from 2026-07-01 00:00 to 2026-11-14 23:59 UTC, so every 5-day hold ends before 11-21. The
   name must have been listed on Binance at least one day before the entry.
6. **Headlines for the scorer:** the 40 newest distinct headlines naming the company, of any tone, from the 48 hours
   before entry up to t.
7. **Cap:** if there are more than 500 stories, a random 500 are scored, seeded with 20261122. Stories, sample and
   placebo times are written to `v2/stories.jsonl` and `v2/placebo.jsonl` and committed before any call.

## Scorer (`v2/score.py`)
- **Model:** `claude-opus-5-5`, effort `medium`.
- **No tools:** `--tools ""`, so no web search and no fetch.
- **Where it runs:** called through `c.llm` on a GitHub runner, from workflow `screen.yml`, because the lab's Claude
  token lives there. The cost is logged to `lab/state/usage.jsonl` as `exp:screen-M-news-v2`.
- **Failures:** a failed or unparsable answer gets one retry, then counts as unscored.
- **Prompt:** the verbatim text is `PROMPT` in `v2/score.py`. It gives the company, the ticker, the decision time and
  the headlines (time, outlet, headline), and asks two things:
  1. Is this a NEW negative development for the company itself? Price-only and market-wide news do not count.
  2. What return does Claude expect for the perpetual minus QQQ over the next 120 hours, given how much the price
     has likely moved already?
- **Answer:** JSON with `new_negative`, `kind`, `abnormal_5d_pct`, `p_down_3pct` and `why`.
- **Trigger:** short when `new_negative` is true and `abnormal_5d_pct` ≤ −2.0. Fixed here and never tuned.

## Returns (`v2/evaluate.py`)
- **Entry:** the open of the first 5-minute candle at or after the entry time.
- **Exit:** the open of the first candle at or after entry + 120 hours. Exits at 24 and 72 hours are readouts.
- **Unit, hedged:** a = −(r_name − r_QQQ) + funding the short received over the hold − cost.
- **Unit, raw:** −r_name + funding − cost. This is what a plain short earns.
- **Book:** the bank is $1,000 and each short is $100. The monthly return is shorts a month × mean net a ÷ 10.

## Costs
Both levels are per unit, for the round trip.
- **Hedged unit:** 0.40% primary (fees 0.05% a side on two legs, plus spread). 1.20% stress.
- **Raw short:** 0.30% primary, 1.00% stress.
- **Walt readout:** 0.38%, from version 1 (fee 0.09% a side plus 0.10% spread a side).
- **Funding:** the actual Binance history over the hold. Shorts receive positive rates.

## Control
1. **Primary control: stories Claude did not trigger.** The test is a Welch t of trigger units against non-trigger
   units. It asks whether Claude's choice adds anything beyond "a story broke".
2. **The mechanical baseline:** short every scored story, with no LLM.
3. **Placebo:** the same name at a random batch time 3-30 days before each story, with no trigger for that name
   within 2 days, seeded with 20261122, priced by the same code. Its gross hedged mean should be about zero.

## Bar
The screen passes, and the director may then build a forward experiment, only if all of these hold:
1. **Break-even.** The trigger units' mean net hedged a is at least 0 at primary costs.
2. **Beats its control.** The Welch t of trigger against non-trigger is above 0. The t is reported.
3. **Testable forward.** n = (2.84 · sd ÷ mean)² must fit in 42 days at the screen's trigger rate. If it does not,
   the result is "signal on history, not testable forward in one stage", and the next step is Daniel's call.

**Readouts (reported, never judged):**
- **Daniel's question:** how many shorts won after costs, out of how many, raw and hedged.
- Results at 24 and 72 hours.
- Spearman correlation between the forecast and the realized return, across all scored stories.
- Calibration of `p_down_3pct`.
- Results at stress costs, winsorized at 2.5/97.5%, and without the single best unit.
- The Walt subset.
- Results by kind.
- Every OpenAI story.
- **10x leverage, raw short, $100 margin.** The short is liquidated if the 5-minute high reaches +(10% −
  maintenance) during the hold:
  - on Binance, with the symbol's own maintenance, which gives about +7.5%;
  - on Walt, with 6%, which gives +4%.

## Falsifier
The screen is void, with no verdict, if any of these holds:
- The placebo's gross hedged mean is outside ±1% with |t| > 2.
- More than 15% of the scored stories have no prices.
- More than 5% are unscored.

## Power
- **Spread:** from version 1, the short side's 5-session return over the market on Walt names had sd 10.8% (robust
  8.2%), over 209 events in 2026-01..06 (`notes/sigma.py`).
- **Events needed** for t ≥ 2 at 80% power, n = (2.84 · sd ÷ edge)²: 941 at a 1% edge, 235 at 2%, 105 at 3%, and 38
  at 5%.
- **Supply** (`v2/stories_summary.json`, written before any score or price):
  - 454 stories, all scored because the count is under the cap of 500.
  - 213 are on Walt names.
  - By month: 92, 96, 91, 112, and 63 for the half of November.
  - 470,032 matched headlines in all.
  - If Claude triggers on 30-50% of them, there will be about 135-225 shorts. That detects an edge of about 2-2.6% a
    short.
  - Daniel's 30-50 news items would detect only about 4-6%.

## Cost of this screen
- **Scoring:** at most 500 calls, plus retries.
  - The mean is measured on the first 20 calls. The run stops if it is above $0.15 a call.
  - A hard stop at $77 notional, which is 17% of the weekly limit at $4.54 per 1%.
  - Expected: $0.04-0.10 a call, so $20-50, or 4-11% of the weekly limit.
- **This session's own work:** building, downloads and analysis, on Daniel's interactive usage.
- **Time:**
  - news download, about 25 minutes;
  - scoring, 1-2 hours on the runner with 4 calls in parallel;
  - evaluation, about 20 minutes of Binance requests.

## Stop
- One run, and one look.
- **Output:**
  - `v2/results.json` and `v2/units.jsonl`;
  - a `strategies.md` row;
  - a map log line for family M;
  - a `LEARNINGS.md` entry;
  - a plain-words entry.
- **Next step:**
  - a pass becomes a forward protocol in `experiments/E<n>-*/` with `--needs-llm`, on GDELT files and Binance
    archive prices;
  - a fail is dev-dead for this prompt and trigger.
