# Screen: short US stocks after bad company news, chosen by Claude reading the filing (family M)

Written 2026-11-22 by an interactive session, before any result. Daniel's idea, relayed by his Orchestrator session the
same day: collect company news, let Claude judge which items can push a stock down, short those, and measure on
unbiased data how many of the shorts would have won. He wants to trade through Walt.

**Status: protocol only.** Nothing in this folder may be run until Daniel says go. Neither the director nor the
observer runs this screen or registers family M before that. The sha256 of this file is recorded in
`reports/session-20261122-1124.md`. Changing a rule after that is a new protocol.

## Hypothesis
**Claude reads company filings better than the price reacts to them.** When a company discloses bad news in an SEC
filing, the stock keeps underperforming the market for days. The reason is that the bad part is buried in legal text
(an auditor quits, a lender can call its loans, the company doubts it can survive), the stock is little followed, or
the news lands after the close. Claude reads the whole filing within minutes. A short opened after the filing earns
the drift.

**Who pays:** holders who sell late, and buyers who read the headline but not the text.

**Against:**
- Big-company headlines are priced in within minutes. Strategies #12 and #13 in `knowledge/strategies.md` found the
  market better than Claude on public evidence.
- Shorts in small stocks get squeezed. In 2026 the delisting short (strategy #9) flipped from +11% to −8.3%.
- Borrowing small stocks costs a lot, and no keyless source shows the cost (Costs).

### Walt changes the hypothesis
Walt (formerly Wallet in Telegram) trades perpetuals through the Lighter exchange. Sources:
- Walt's help center (fetched 2026-11-22):
  - https://help.walt.io/article/634-trade-and-trading-assets-in-wallet
  - https://help.walt.io/article/716-supported-tokens-in-wallet
  - https://help.walt.io/article/50-fee-rates-and-limits
  - https://help.walt.io/article/1080-welcome-to-walt
- Walt's launch post for perpetuals (2026-04-02): https://x.com/walt_io/status/2039674441186308357
- Lighter's public API, `GET https://mainnet.zklighter.elliot.ai/api/v1/orderBooks` and `orderBookDetails`, read
  keyless on 2026-11-22.

**What Lighter lists:**
- 210 active perpetuals.
- About 41 of them are US-listed single stocks, all large or heavily traded:
  - NVDA, GOOGL, AAPL, META, MSFT, TSLA, AMZN, MU, INTC, CRCL, NBIS, AMD, BMNR, COIN;
  - MSTR, HOOD, IREN, CBRS, DELL, ORCL, PLTR, SNDK, LITE, MRVL, CRWV, IBM, TTWO, MRNA;
  - RKLB, BE, AVGO, AAOI, GME, NOW, GEV, QCOM, WDC, and the foreign filers BABA, TSM, ASML, ARM.
- The rest are crypto, indices, ETFs, metals, FX, non-US stocks and pre-IPO names.
- Walt does not publish which of Lighter's markets it shows. Its own launch post said "50+ markets", and the help
  center says some perpetuals "may not be displayed" by jurisdiction.

**No small caps.** Over 2026-07-01..11-21, the 41 names filed 219 8-Ks and 62 6-Ks. None of them carried an auditor
change, a restatement, a debt acceleration or a delisting notice. Their items were earnings (70), material
agreements (30), officer changes (27) and other disclosures (EDGAR submissions API, read 2026-11-22,
`notes/walt8k.py`; the market list is `notes/lighter_stock_markets_20261122.json`).

So the venue Daniel named can trade only the part of the idea where it is weakest. This screen therefore runs two
arms, each judged on its own:
- **Arm W (Walt names):** every filing by those 41 names. This answers Daniel's question as asked: would Claude's
  shorts on Walt have won? It is small and has little power (Power).
- **Arm B (broad market):** filings with the specific bad items, across all liquid US-listed stocks. This tests
  whether Claude's reading carries signal at all. A pass here cannot be traded on Walt; it would need a broker that
  lends small stocks.

## Data
All sources are keyless.
- **Filings: SEC EDGAR.**
  - `efts.sec.gov/LATEST/search-index` (full-text search) lists filings with form, items, CIK and file date.
  - `data.sec.gov/submissions/CIK##########.json` gives each filing's `acceptanceDateTime`, the time the SEC
    published it, which is the information time.
  - Both answered from the Mac with a generic User-Agent on 2026-11-22.
  - **Filing documents** (`www.sec.gov/Archives/...`) answered 403 to that User-Agent. The SEC requires a declared
    User-Agent with a contact email. **Daniel must choose which email the lab may send in that header before this
    screen can read any filing text.**
  - Rate: the SEC allows 10 requests a second, so the lab caps itself at 9.
- **Prices: Yahoo chart API** (`query1.finance.yahoo.com/v8/finance/chart`), daily split-adjusted open, high, low
  and close, reachable from runners (`LEARNINGS.md`, "Ops"). SPY is the market.
- **Venue facts for Arm W:** Lighter `orderBookDetails` (margin fractions) and `fundings` (hourly funding).
- **Known at decision time:** the filing text and its acceptance time. Listing and liquidity filters use only the 20
  sessions before acceptance.
- **The scorer sees nothing published after the acceptance time.** Claude Opus 5.5's training data end in June 2026,
  and every filing in the window is from July 2026 or later (method rule 7).

## Rules
1. **Window.** Original filings (form exactly `8-K`, or `6-K` for the four foreign filers in Arm W; no `/A`) accepted
   from 2026-07-01 00:00 ET through the last trading day D for which D + 5 sessions has closed before the run starts.
2. **Arm W events.** Every filing in the window by the 41 names listed under Hypothesis. Filings by one company on
   the same calendar day form one event, with their texts joined.
3. **Arm B events.** Original 8-Ks in the window that meet all of these:
   - **Item:** they carry at least one of these items, read from `_source.items`:
     - 1.03, bankruptcy;
     - 2.04, a lender can call its loans;
     - 2.06, material impairment;
     - 3.01, delisting notice or failure to meet a listing rule;
     - 4.01, auditor change;
     - 4.02, earlier financials can no longer be relied on.
   - **Or a going-concern doubt:** the text says "substantial doubt".
   - **Listing:** the filing's own cover page names Nasdaq, the New York Stock Exchange or NYSE American in its
     Section 12(b) table. That is the listing at the time of the filing. Yahoo's `exchangeName` shows today's
     listing, which looks ahead: it drops companies delisted since, and those are the shorts' best outcomes.
   - **Price:** the last close before acceptance is at least $1.
   - **Liquidity:** the median daily dollar volume of the 20 sessions before acceptance is at least $1M.
   - **Overlap:** the company is not an Arm W name.

   One event per company per 10 sessions: a later filing inside that span is dropped.
4. **Cap.** If Arm B has more than 600 events, a random 600 are scored, seeded with 20261122. The seed and the list
   are written before any call.
5. **Decision time** T = acceptance + 15 minutes, which allows for reading time.
6. **Entry.**
   - If T is on a US trading day at or before 15:45 ET, the short opens at that day's close.
   - Otherwise it opens at the next session's open.
7. **Score.** One call per event, before its entry, with the prompt in "Scorer". It returns `abnormal_5d_pct`, the
   expected stock return minus SPY's over the next 5 sessions from entry, in %.
8. **Trigger.** Short when `abnormal_5d_pct` ≤ −3.0. This threshold is fixed here and never tuned.
9. **Exit.** Close the short 5 sessions after entry, at the same kind of price (close to close, or open to open).
   There are no stops at 1x.
10. **Unit return.** a = −(stock return − SPY return) over entry to exit, net of the arm's costs. This is the short
    book's return over the market.
11. **Book.** The bank is $1,000, and each short is $100 notional at 1x. At most 10 shorts are open at once. Triggers
    are taken in time order. A trigger that finds 10 shorts open is skipped and counted.
12. **One look.** The prompt, the threshold, the horizon and the costs are all fixed here. Each arm is run once and
    read once. A different prompt or threshold is a new protocol, tested only on filings after its own date.

## Scorer
- **Model:** `claude-opus-5-5`, effort `medium`.
- **No tools:** no web search and no fetch.
- **How it is called:** through `c.llm` (`lab/common.py`), so the cost is logged to `lab/state/usage.jsonl`.
- **Input:**
  - ticker, company name, form, items and acceptance time;
  - the main document and EX-99 exhibits, with HTML stripped;
  - the first 40,000 characters, with a line saying whether the text was cut.
- **Failures:** a failed or unparsable answer gets one retry. After that the event counts as unscored. If more than
  5% of an arm's events are unscored, that arm is void.

The prompt, verbatim, with `{...}` filled in:

```
You are judging one SEC filing for a stock-market study. Use only the text below and what you knew before it was
published. Do not guess what happened after.

Company: {name} ({ticker}). Form {form}, items {items}, made public by the SEC at {acceptance ET}.
{text}
{truncation line}

Question: over the 5 US trading sessions after the first price at which someone who read this filing could trade
(the close of the same day if it was published before 15:45 ET on a trading day, otherwise the next open), what
return do you expect for this stock MINUS the S&P 500 (SPY) return, in percent? Consider how much of the news the
market already knew or will price instantly, and how hard it is to find in the text.

Answer with one JSON object and nothing else:
{"abnormal_5d_pct": <number>, "p_underperform_5pct": <probability 0-1 that it trails SPY by 5% or more>,
 "why": "<at most 25 words>"}
```

## Costs
Each cost is per trade, at 1x, with a primary and a stress level.

**Arm W (a Walt perpetual):**
- **Fee:** Walt's base tier, 0.09% per side, so 0.18% for the round trip (article 634).
- **Spread and slippage:** 0.10% per side primary, 0.50% stress.
- **Funding:**
  - Over 30 days to 2026-11-22, the hourly funding of NVDA, TSLA, MSTR, COIN, PLTR, AMD and SPY on Lighter averaged
    a rate equal to about 4-14% a year, paid by longs to shorts (`notes/funding.py`). The units of the API field
    are not confirmed.
  - Primary 0; stress, shorts pay 0.20% a trade.
- **Total:** 0.38% primary, 1.38% stress.

**Arm B (a stock short at a broker; not tradable on Walt):**
- **Spread and slippage:** 0.50% per side primary, 1.50% stress.
- **Borrow:** 30% a year for 7 calendar days, about 0.6%, primary; 150% a year, about 2.9%, stress.
- **No keyless source gives borrow fees.** These levels are assumptions, and the stress level covers hard-to-borrow
  names.
- **Total:** 1.6% primary, 5.9% stress.

**Both arms:** dividends owed by the short are ignored. A 5-session hold rarely spans an ex-date.

## Control
Each arm has three:
1. **Primary control: the same arm's events that Claude did not trigger.** These are scored but not shorted, and are
   measured with the same entry, exit and costs. The t-statistic is a Welch t of trigger units against non-trigger
   units. It asks whether Claude's choice adds anything beyond "a filing happened".
2. **The mechanical baseline:** short every event in the arm, with no LLM. Arm B's baseline asks whether bad-item
   8-Ks drift at all.
3. **Placebo for the pipeline:** the same ticker on a random date 20-60 sessions before each event, with no filing by
   it within 5 sessions, seeded with 20261122, through the same price code. Its mean a should be about zero.

## Bar
The screen passes an arm, and the director may then build a forward experiment for it, only if all of these hold
on that arm:
1. **Break-even.** The trigger book's net return at primary costs is at least 0. This is the charter's funnel gate.
2. **Beats its control.** The trigger units' mean a is above the non-trigger units' mean a (Welch t > 0). The t is
   reported.
3. **Testable forward.** A forward stage of at most 42 days must have 80% power for t ≥ 2 at the screen's own
   per-trade effect. It uses n = (2.84 · sd ÷ edge)² and the arm's trigger rate per month seen in the screen.
   - If that n does not fit in 42 days, the arm is recorded as "signal on history, not testable forward in one
     stage" and gets no slot.
   - The pivot is then Daniel's call, not the lab's.

**Readouts (reported, never judged):**
- The answer to Daniel's question: how many of the shorts won after costs, out of how many.
- Results at 1 and 20 sessions.
- Spearman rank correlation between `abnormal_5d_pct` and realized a across all scored events. This is the
  strongest single test of whether the reading carries signal.
- Calibration of `p_underperform_5pct`.
- Results at stress costs.
- A Welch t with each arm's a winsorized at its 2.5th and 97.5th percentiles. Arm B's tails are fat (Power), so this
  shows whether a few squeezes or collapses decide the answer.
- Results without the single best unit.
- Arm W at 5x and 10x leverage, with liquidation on the daily high. Lighter's maintenance margin is 6% on the 10x
  names and 3% on the 20x names, and Walt charges a 1% liquidation fee (article 634).
  - At 10x a short is liquidated by a rise of about 4%.
  - LEARNINGS #2 found that stop distance sits inside one day's normal move.
  - So leverage only multiplies the 1x answer, minus liquidations; it never turns a loss into a gain.

## Falsifier
The screen is void, with no verdict on either arm, if any of these holds:
- **The placebo fails:** its mean a is outside ±1% with |t| > 2.
- **Prices are missing:** more than 15% of an arm's events have no Yahoo prices for their window. Delisted companies
  vanish from Yahoo, and they are the shorts' best outcomes, so missing prices bias the screen against the idea.
- **Scores are missing:** more than 5% of an arm's events are unscored.

## Early stop
Not applicable to a one-look screen. A forward protocol, written only after a pass, will state its early-pass and
futility tests.

## Power
**Per-event spread.** The spread of 5-session returns over the market, short side, comes from filings before the
window (2026-01-05..06-15, `notes/sigma.py`). These events are not part of the test.
- **Walt names, all 8-Ks:** 209 events, sd 10.8% (robust sd 8.2%).
- **Broad bad-item 8-Ks:** 168 events, sd 27.4% (robust sd 7.6%). The tails are fat, from squeezes and collapses.

**Events needed** for t ≥ 2 at 80% power, with n = (2.84 · sd ÷ edge)²:

| Edge per short, net | Arm W (sd 10.8%) | Arm B (sd 27.4%) |
|---|---|---|
| 1% | 941 | 6,050 |
| 2% | 235 | 1,514 |
| 3% | 105 | 673 |
| 5% | 38 | 242 |
| 8% | 15 | 95 |

**Events available:**
- **Arm W:** about 280 filings through 11-21. If Claude triggers on 15-25% of them, that is about 40-70 shorts.
  Arm W can detect only an edge of about 4-5% a short or more. That is implausible on the most-watched stocks in the
  world, so a "no" from Arm W is weak evidence, and a "yes" would need to be large.
- **Arm B, supply.** From 07-01 to 11-14 there were 1,008 original 8-Ks with a bad item or a going-concern doubt,
  970 of them with a ticker (`notes/pool.py`).
  - 151 pass the price and liquidity filters on a ticker Yahoo shows as exchange-listed today.
  - That probe filtered on today's listing, which looks ahead. The screen reads the listing from the cover page
    instead, so expect about 150-250 events.
  - Items among the 151: going-concern doubt 46, delisting notice 44, auditor change 40, impairment 10,
    restatement 10, debt acceleration 3, bankruptcy 1.
  - 20-37 a month.
- **Arm B, power.**
  - If Claude triggers on half of the events, that is about 75-125 shorts.
  - At the raw sd, that detects only an edge of about 7-9% a short. If the winsorized readout is the right scale
    (robust sd 7.6%), it detects about 2%.
- **Forward stages cannot confirm either arm** unless the effect is very large (Bar 3).
  - **Arm B:** a 42-day stage holds about 45-70 events and 25-35 shorts, which detects only about 13-16% a short.
  - **Arm W:** a 42-day stage holds about 85 filings and 13-21 shorts, which detects only about 7% a short.
  - Each month after the window adds about 35-50 Arm B events, so a later rerun on a longer window gains power
    without any change to these rules.

**The money bar** (charter: +5% a month on the bank): at $100 a short on $1,000, a month's return is (shorts a
month × net edge) ÷ 10.
- At 10 shorts a month (Arm W), the bar needs about +5% net a short.
- At 40 shorts a month, it needs about +1.25%.

**Why 30-50 news items are not enough:** at Arm W's spread, 40 shorts detect only an edge of about 5% a short. With
Arm B's fat tails, 40 shorts detect only an edge of about 12%.

## Stop
- One run per arm, and one look.
- **Output:**
  - `results.json` in this folder;
  - a `strategies.md` row per arm;
  - a map log line for family M;
  - a plain-words entry, as the director's rules state.
- **Next step:**
  - an arm that passes the Bar becomes a forward protocol in `experiments/E<n>-*/`, with `--needs-llm`;
  - an arm that fails is dev-dead.

**Expected cost:** see "Cost of this screen" below.

## Cost of this screen
The cost is an estimate, and it starts only after Daniel's go and his choice of the SEC contact email.

- **Building.** The scripts, the downloads and a dry run take about one director-sized run. That is $8-13 notional,
  or 2-3% of the weekly limit, judging by the four director runs in `lab/state/usage.jsonl` ($8.35-13.36 each).
- **Scoring.**
  - About 280 events in Arm W and 150-250 in Arm B, so 430-530 calls to Opus 5.5 at medium effort.
  - At list price ($4 per million input tokens, $20 per million output) a call costs about $0.05-0.12. That assumes
    about 6-10k tokens in and 1-3k out, thinking included.
  - $22-64 in all, which is about 5-14% of the weekly limit at $4.54 per 1% (`lab/state/budget.json`).
- **Cost guard.** The first 20 calls measure the real cost. The run stops if their mean is above $0.15 a call.
- **Scheduling.** Scoring is spread over two days, so the lab's own roles stay under the 50% ceiling.
- **Time.** About half a day in all:
  - 1-2 hours to build;
  - about 10 minutes of downloads at 9 requests a second;
  - 40 minutes to 2 hours of scoring, with 4 calls running in parallel;
  - minutes for the arithmetic.
