# Screen v3-Neon: does another model read the same headlines better? (family M)

Written 2026-11-22, before any Neon prediction. Code: `neon/`. Zero Claude-limit tokens for predictions; they use
Daniel's Cursor quota.

## Request
Daniel, relayed by his Orchestrator session, verbatim: «Я бы хотел еще как часть экспериментов добавить
тестирование других моделей - например в нашей гипотезе мы можем заменить выполнение задачи с одной модели на другую
через Cursor и посмотреть насколько отличаются цифры». The Orchestrator approved this plan on 2026-11-22. A live
experiment on Neon and any change to charter rule 2 are outside this approval.

## Model
- Gemini 4 Neon through the Cursor CLI: `cursor-agent -p --mode ask --model gemini-4-neon-medium --trust --workspace <empty folder>`.
- **Effort medium,** the same level as Claude's v3 run (`claude-opus-5-5`, effort medium), so the two differ in model, not effort.
- No web search in this mode. Each call runs in a new empty folder: Neon sees no repo file, key, cache or price.

## Step 0: knowledge-leak probe (before any batch)
One call (`neon/run.py probe`) asks:
- Neon's knowledge horizon;
- Bitcoin's daily close on six dates: 03-20 and 05-20 as a check, 07-20, 08-20, 09-20 and 10-20 as the test;
- whether it knows how five headlines moved their stock;
- up to three dated events from August to October 2026.

The five headlines (`neon/probe_headlines.json`) are the v3 headlines outside the subset with the largest realized
24-hour moves (+25.7% to −11.7%). They were chosen by outcome on purpose, because that is where a leak would show.

**STOP (no batch runs) if any of these hold:**
- (a) Neon's Bitcoin close is within 3% of the true close on 2 or more of the 4 test dates. True closes: Binance
  BTCUSDT daily candles, fetched after Neon answers.
- (b) It claims a direction for at least 4 of the 5 headlines and gets at least 4 right.
- (c) It names an August-October 2026 event with a date that the GDELT headlines in v2's database confirm.

## Headlines (`neon/make_batches.py`, blind to prices)
- **Sample:** from v3's 1,161 frozen headlines (`v3/news.jsonl`, commit 57c8924), at most 10 per company, drawn with
  seed 20261125. That gives 367 headlines on 76 companies.
- **Ten batches** (76, 61, 45, 38, 32, 27, 25, 22, 21 and 20 headlines). A company appears at most once per batch,
  so a later headline cannot reveal what an earlier one about the same company did. The order inside each batch is
  shuffled.
- **Batching is the one difference from Claude's run, and it is disclosed:**
  - A Neon call takes many minutes, so it judges a batch, not one headline.
  - Headlines about other companies in the same batch remain visible to it.
  - The prompt tells it to judge each headline as if alone.
  - Claude's questions and answer fields are reused verbatim.

## Running (`neon/run.py batches <empty folder>`)
- **One batch at a time.** Each batch's raw answer (`neon/raw/`) and parsed predictions (`neon/predictions.jsonl`)
  are committed and pushed before the next batch starts.
- **No automatic retry.** The run stops at a non-zero exit, or when fewer than 90% of a batch parse. A Cursor limit
  or quota message replaces the answer, so a short parse catches it.
- A headline that does not parse is unscored.

## Checks (`neon/check.py`, after all batches are committed)
- **Prices:** the 24-hour abnormal moves and the short returns v3 already computed (`v3/checked.jsonl`) for the same
  headlines. No new price is downloaded, and none was ever shown to Neon.
- **Neon alone, scored by v3's rules (`PROTOCOL-v3.md`):**
  - predicted-down hit rate against the 12.0% control base rate;
  - predicted-up hit rate;
  - Spearman correlation of `abnormal_24h_pct` with the realized move;
  - shorts with direction "down" and `abnormal_24h_pct` ≤ −2.0, net hedged and raw.
- **Paired with Claude on the same headlines:**
  - Among headlines that moved 2% or more against QQQ, a model is right when it predicted that direction.
  - McNemar's exact test on the headlines where exactly one model was right.
  - Their agreement on direction.

## Bar (fixed here)
**Neon alone:**
- **SIGNAL:** shorts net hedged mean above 0 with t ≥ 2.0, and raw mean above 0.
- **PREDICTS, NOT TRADABLE:** predicted-down hit rate at least 10 points above base, with z ≥ 2.0.
- **NO** otherwise.
- **VOID** if more than 5% of headlines are unscored.

The luck bar is max(2, √(2 ln k)) with k = 2 models on this set, which is 2.0.

**Difference:** **DIFFERENT** if McNemar p < 0.05, otherwise **NO CLEAR DIFFERENCE**.

**After a SIGNAL or PREDICTS:** the result goes to Daniel. Whether to run Neon forward needs his charter decision.

## Power
- Claude called a 2% move on about 4% of headlines, which on 367 headlines would be about 15 calls. If Neon calls as
  rarely, only a hit rate near 40% (against 12%) would reach z ≥ 2.
- A paired difference needs about 10 or more discordant headlines to reach p < 0.05.
- So this screen can show only a large difference between the models, not a small one.

## Cost
- Claude's limit: only this session's work, with no Claude predictions.
- Cursor: 1 probe call plus 10 batch calls of about 5-40 minutes each. Cursor's quota is shared with Daniel's other
  work, so a limit message stops the run.
