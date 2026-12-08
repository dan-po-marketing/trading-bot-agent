# Notes for screen 43 (director, 2026-12-08)

Research folder: no freeze, no verdict. Every run is logged in `lab/state/screens.jsonl`.

- `probe_daily.py` (before the freeze, counts only): the catalogue of Kalshi's daily, hourly and 15-minute series
  outside sports, weather, mentions and crypto, with settled-event counts on both routes. Output: `work/daily.json`.
- `probe_gas_rules.py` (before the freeze, no prices): rules text, strikes, open and close times of the gas and diesel
  series (`KXAAAGASD`, `KXAAAGASW`, `KXAAAGASDCA`, `KXAAAGASDTX`, `KXDIESELD`). Output: `work/gas_rules.json`.
- `explore_gas_diag.py` (after the verdict of `screens/2026-12-08-gas-trend/`, information only): the result before
  costs, the half quote and fees, calibration and forecast accuracy, through the frozen `screen.py`'s functions
  (lead directive 7's diagnosis; the class line "above zero before costs"). Output: `work/gas_diag.json`.
