# X insiders — one-off test protocol

Frozen 2026-12-07, before any post from Grok has been seen. Nothing below
changes after `posts.jsonl` arrives; a change after that is a new test.

Question: can the model read a post by an early-posting individual and say
which way a liquid asset moves next, often enough to pay costs? And how much
of the move is left one hour after the post?

## 1. Input and verification

- Input: `accounts.json`, `posts.jsonl`, written by Grok per `GROK_TASK.md`.
- Every post is re-read by id through the keyless endpoint
  (`cdn.syndication.twimg.com/tweet-result?id=<id>&token=a`). Text and time are
  taken from the endpoint, not from Grok. A post the endpoint does not return,
  or whose text differs from Grok's in meaning, is dropped and counted.
- Replies, reposts and posts that only link an article by a news outlet are
  dropped (the test is about first-hand statements).
- If more than 1,500 posts survive, a fixed-seed sample (seed 20261207) of
  1,500 is taken, evenly per account.

## 2. Blind judgment

The judge is the model in this session, with no web access during judging and
no price read for any date after 2026-06-30. It sees only: handle, field,
post time (UTC), post text. It does not see Grok's `why_included` or
`reputation_note`.

For each post it writes one line to `judgments.jsonl`:

- `tradable`: yes / no. Yes only if the post names or plainly implies one
  instrument from the list in §3 and a direction.
- `asset`, `direction` (up / down), `horizon` (1h / 24h),
  `confidence` (1, 2, 3), `reason` (one sentence).

`judgments.jsonl` is committed and pushed before step 3 starts. The commit id
is quoted in the result.

## 3. Prices and trades

- Instruments: the 50 largest Binance USDT perps by volume (1-minute bars from
  `data.binance.vision`); US stocks and ETFs above $5bn market value (Yahoo:
  5-minute bars from 2026-10-08, hourly before that).
- Entry A: first bar that opens at least 1 minute after the post.
  Entry B: first bar that opens at least 60 minutes after the post.
- Stocks: a post outside regular hours enters at the next regular open; those
  trades are reported in their own row. Stock entry A before 2026-10-08 is the
  next hourly bar and is labelled so.
- Exit: the judged horizon after entry (1 h or 24 h; 24 h for a stock means
  the same time next session).
- Return: signed by the judged direction, minus round-trip cost: 0.10% for
  BTC/ETH perps, 0.16% for other perps, 0.10% for stocks. No leverage.
- Market-adjusted return: minus the BTC move for other crypto, minus SPY for
  stocks, over the same bars. Reported next to the raw one.
- Posts about the same asset within 24 h form one cluster; t-values are
  computed on cluster means.

## 4. What is reported

One table: rows = entry A, entry B; columns = clusters, share right,
mean net return per trade, t. Split by field, by confidence, and by
crypto / stocks. Plus: posts dropped at verification (count and share), and
the five trades that carry the most profit and loss.

## 5. Pass line

- PASS: at least 100 clusters, entry A mean net return above 0 with
  t ≥ 2.72 (the lab's luck bar counting this as test 40).
- SUGGESTIVE: t between 2.0 and 2.72, or fewer than 100 clusters with t ≥ 2.0.
  Not a result; repeat on new posts.
- FAIL: anything else.
- Entry B decides the tooling, not the verdict: if A passes and B does not,
  the edge needs a live feed read within minutes; if both pass, an hourly
  read is enough.

## 6. Account weight

Posts are split by time: first half to score, second half to test.
Account score = (right calls + 5) / (calls + 10) on first-half posts.
Test: second-half trades of accounts scoring above the median against those
below. Reported as a difference with its t-value. With at most 40 posts per
account this is a rough reading, and is called one.

## 7. What this test cannot show

- Deleted posts are gone, and false posts are the ones that get deleted. The
  history is cleaner than a live feed.
- Grok knows what happened after each post and may pick accounts and posts
  that turned out right, whatever the task says. The result leans up.
- So a PASS licenses a forward paper run on a live feed. It is not proof.
- One refinement round is allowed after a FAIL, on posts not used here, and
  only if the change is to the mechanism or the population (lead directive 7).
