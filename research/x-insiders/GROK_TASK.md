# Task for Grok (one-off collection from X)

You are collecting raw material for a test. Another model will later read each post **without knowing what happened next** and predict the price move, so you must not select, rank or annotate posts by whether they turned out true or moved a price. Do not add your own opinion of a post anywhere.

Write two files in this folder (`research/x-insiders/`): `accounts.json` and `posts.jsonl`. When done, run `git add research/x-insiders && git commit -m "x-insiders: one-off collection" && git push`.

## 1. accounts.json — 60 to 100 accounts
Individuals on X (real name or pseudonym), **not** news outlets, companies, exchanges, funds' official accounts or aggregator bots, who are known for posting information before the press does. Aim for about a quarter in each field:
- crypto (on-chain sleuths, protocol insiders, exchange-listing leakers, security researchers);
- listed companies and industries (supply-chain leakers, chip and hardware leakers, product leakers, industry analysts with sources, short sellers who publish their own research);
- AI and science (researchers and leakers who post results, model releases or papers before they are announced);
- macro and policy (people with sources on central banks, regulation, legislation).

Rules for the list:
- at least 20,000 followers;
- active between 2026-07-01 and today;
- chosen by reputation for being early, **not** by being right: include accounts with a mixed or bad reputation for accuracy too, and say so in `reputation_note`.

One JSON array. Each item: `{"handle": "...", "field": "crypto|companies|ai_science|macro_policy", "followers": 12345, "identity": "real_name|pseudonym", "why_included": "one sentence", "reputation_note": "what people say about its accuracy, one sentence, or 'unknown'"}`.

## 2. posts.jsonl — their posts from 2026-07-01 to today
For each account, every **original** post (no replies, no reposts; a quote post counts only if it adds a claim) that states something new about a named tradable thing: a crypto asset, a listed company, an index, a commodity, or a technology closely tied to listed companies or crypto (for example a claim that an encryption scheme is broken). Skip opinions, charts, price targets, memes, jokes, promotions and commentary on news already published elsewhere.

If an account has more than 40 such posts, keep 40 spread evenly over the period (do not keep "the best" 40).

One JSON object per line:
`{"handle": "...", "url": "https://x.com/<handle>/status/<id>", "id": "<id>", "posted_at_utc": "2026-08-14T13:27:00Z", "text": "<the full text, verbatim>", "named_things": ["BTC", "NVDA"]}`

- The `id` and `url` must be real: the test re-reads each post by its id, and a post that cannot be found is dropped.
- `text` verbatim, no summary, no translation.
- Do not include likes, reposts, replies or anything written after the post.

## 3. At the end print
The number of accounts by field, the number of posts by field and by month, and anything you could not do (for example accounts whose older posts you could not reach).
