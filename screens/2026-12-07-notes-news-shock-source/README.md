# Notes, 2026-12-07 (director): the news-shock screen's sources

Research that tests no rule (`screens/README.md`, section 9). It serves screen 39, `screens/2026-12-07-news-shock/`
(lead directive 7). Nothing here reads a price, a trade or an outcome; every run is logged in `lab/state/screens.jsonl`.

- `survey.py gdelt`: GDELT 2.0 GKG file sizes (HEAD requests) on 8 dates from 2026-07-01 to 2026-12-06, all present
  (2.1-6.5 MB zipped), and one file's timing and layout (`work/gdelt_shape.json`): 6.2 MB zipped, 19.2 MB raw,
  1,429 articles in 15 minutes, 27 tab-separated fields, the title in `<PAGE_TITLE>`; download 0.12 s, unzip 0.06 s.
  It printed keyword counts, no headline.
- `survey.py binance`: which Binance USDⓈ-M perps have 1-minute archive files (`work/binance_cover.json`):
  BTCUSDT, ETHUSDT, SOLUSDT, XAUUSDT and PAXGUSDT from before 2025-12; SPYUSDT, QQQUSDT and IWMUSDT from the 2026-06
  monthly file (404 for 2025-12 and 2026-03); daily files to 2026-12-06; November funding files for all.
- `scan.py <first day> <last day> [workers]`: every English GKG batch from 2026-06-17 to 2026-12-04; keeps the
  articles whose title names a crypto or stock-market term (its regexes) with batch time, outlet, URL, title, tone
  and GDELT's precise publication stamp, in `logs/news-shock/gkg/` (git-ignored), plus each batch's status.
  The screen's `probe_events.py` applies the screen's own rules to this extraction. It ran in several 17-minute
  slots, three of them at once on separate date ranges (the CPU, 2 cores, was the limit: about 9 days a minute).
