# Screen v3: blind predictions of how bad news moves a company (family M)

Written 2026-11-22, before any v3 prediction or v3 price. Code: `v3/`.

## Daniel's request
Relayed by his Orchestrator session the same day. His words, verbatim:

> "Ты можешь также это проверить, найдя просто 50 новостей, независимо оценить их по тому, двинут они рынок или не
> двинут, двинут ли они эту компанию или не двинут. И потом, ну, проверяя, естественно, только те компании, которые
> мы можем торговать. И после этого посмотри, сбылось ли твое предсказание на реальных данных. То есть, чтобы не было
> байса, не смотри эти данные, не скачивай их заранее. То есть, сначала сделай все предсказания."

## Order, and what it proves
1. **This commit.** It holds this file, the headline set (`v3/news.jsonl`), the control times (`v3/control.jsonl`)
   and all v3 code. The headlines were picked by `v3/select.py` from the GDELT headline database built for v2. No
   v3 price has been requested.
2. **The predictions.** A GitHub runner writes them with `v3/predict.py` and commits them as `v3/predictions.jsonl`.
   The model sees one headline at a time: no tools, no prices, no other headlines.
3. **Only after that commit**, `v3/check.py` downloads prices into a new cache file and checks the predictions.

The two commit hashes prove the order.

## Disclosure
**v2 was run first, on the same news period, and came out NO** (strategy 22). Its price cache is not used here. What
v2 showed: after bursts of bad headlines, these stocks did not keep falling. The v3 rules below were written after
seeing that. They differ from v2 in three ways:
- the unit is a single headline;
- the target is the reaction from the moment of publication;
- a short opens when the headline is seen.

## Headlines (mechanical, blind to prices: `v3/select.py`)
- **Source:** every GDELT GKG headline naming one of v2's 161 companies (`v2/universe.py`, unchanged).
- **Filters,** all of which must hold:
  - **Date:** published from 2026-07-01 to 2026-11-19 UTC, after the model's June 2026 cutoff.
  - **Outlet:** one of 29 major outlets, listed in `select.py`.
  - **Tone:** at or below v2's warm-up 25th percentile (−0.87). This is "negative".
  - **No price words:** headlines that mention the price or the market are excluded by a fixed pattern. Examples
    are shares, stock, %, investors, Wall Street, plunge, surge, upgrade and valuation. Their text would give the
    answer away.
  - **Listing:** the company's Binance perpetual was listed at least one day before publication.
- **Duplicates:** the first copy of a headline is kept, and one headline per company per day.
- **Publication time:** GDELT's precise publication stamp when it is not later than the time GDELT saw the
  article. Otherwise, the time GDELT saw it.
- **All eligible headlines are used:** 1,161, of which 741 are on Walt names, not a sample of 50. A sample of 50
  would detect only very large effects (Power).

## Prediction (`v3/predict.py`)
- **Model and settings:** `claude-opus-5-5`, effort `medium`, no tools, through `c.llm`, logged as
  `exp:screen-M-news-v3`.
- **Failures:** one retry, after which the headline counts as unscored.
- **Prompt:** verbatim in `PROMPT`. Claude predicts, from publication:
  1. whether the company's perpetual will move against QQQ by 2% or more within 24 hours, which way, and its
     expected 24-hour return over QQQ (`abnormal_24h_pct`);
  2. whether the headline by itself will move QQQ by 1% or more within 24 hours.
- **Not about the company:** the prompt tells Claude that a headline may not be about the company at all ("Amazon"
  the rainforest), and asks it to say "no move" then.
- **Cost guard:** the run stops if the first 20 calls average above $0.15, or if the total passes $40, which is
  about 9% of the weekly limit.

## Checks (`v3/check.py`)
**Prices.** Binance 5-minute candles of the company's own perpetual, with QQQUSDT as the market, and actual funding.

**1. Did the predictions come true (accuracy, from publication).**
- The realized abnormal move is the company's return minus QQQ's over the 24 hours after publication.
- **"Predicted down"** means `company_move` is true and the direction is "down". Its hit rate is the share with a
  realized abnormal move of −2% or worse.
- **Base rate:** the share with −2% or worse at the control times. These are the same companies at a random time
  3-30 days before each headline, which answers "how often do these stocks fall like this without the news?"
- The same check runs for "predicted up".
- **Readouts:**
  - Spearman correlation of `abnormal_24h_pct` with the realized move, over all headlines;
  - how often "no move" headlines moved anyway;
  - market predictions against QQQ's realized |24 h| ≥ 1%, with its base rate.

**2. Can it be traded (money, from the moment the headline was seen).**
- **Entry:** GDELT's seen time + 15 minutes. This is when a live agent could act.
- **Rule:** short every headline with direction "down" and `abnormal_24h_pct` ≤ −2.0, and close it after 24 hours.
- **Costs, round trip:** 0.30% raw and 0.40% hedged against QQQ, plus actual funding. 0.38% on Walt.
- **10x readout,** on a $100 margin: the short is liquidated if the 5-minute high reaches +(10% − maintenance)
  within the 24 hours. That is about +7.5% on Binance, and +4% on Walt with its 6% maintenance.

## Bar (fixed here)
- **SIGNAL:** the shorts' mean net hedged return is above 0 with t ≥ 2.0, and the mean raw net return is above 0.
  t ≥ 2.0 is the luck bar for the second M test today: max(2, √(2 ln 2)).
- **PREDICTS, NOT TRADABLE:** "predicted down" beats its base rate by at least 10 points, with z ≥ 2, but the money
  test fails.
- **NO:** neither holds.
- **VOID:** any of these:
  - more than 15% of headlines lack prices;
  - more than 5% are unscored;
  - the control's mean abnormal move is outside ±1% with |t| > 2.
- **A SIGNAL** goes to the director as a forward protocol on GDELT files and Binance archive prices. Anything else
  closes v3.

## Power
- **Spread:** the sd of a 24-hour abnormal return on these names is about 3-4%. v2's 24-hour shorts had sd 3.0%.
- **Money test:** with k shorts, t ≥ 2 at 80% power needs an edge of about 2.84 × 3.5 / √k.
  - That is 1.6% at k = 40, and 1.1% at k = 80.
  - At Daniel's 50 headlines, with perhaps 10 shorts, it is about 3.1%.
- **Hit rate:** against a base rate near 15%, 40 "down" predictions need a hit rate of about 26% or more for z ≥ 2,
  and the bar asks for at least 25% (base + 10 points).

## Cost
- 1,161 calls at about $0.02-0.03, so about $25-35, or 6-8% of the weekly limit. Together with v2's $10.73, that is
  under the 17% ceiling.
- Time: about 20 minutes on the runner, and about 30 minutes of price downloads.
