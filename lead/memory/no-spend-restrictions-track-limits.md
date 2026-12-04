---
name: no-spend-restrictions-track-limits
description: Daniel removed token-spend restrictions for Trading Bot work on 2026-12-01; keep tracking plan limits and report them
metadata:
  node_type: memory
  type: feedback
  originSessionId: 00993f8f-82b2-4fdf-bd0a-5a33cd2f2fa0
  modified: 2026-12-01T15:08:39.301Z
---

On 2026-12-01, while I was implementing the lab review, Daniel wrote: «Лимиты отслеживай, но сними любые ограничения». My plan list had a step "Проверить бюджет", and the lab's charter then capped spend at 50% of the weekly limit (30% for screens).

**What I did with it (my reading):** removed the lab's spend ceilings (charter "Budget", `lab/state/budget.json` ceiling 100, warnings at 50/75/90% of the weekly limit that stop nothing), dropped the director's token-based ranking rule, and stopped holding back on subagents in my own sessions. I kept the 6-hour gap between screen runs and the per-run runaway guard, and told him so.

**Why:** he does not want artificial caps below the real subscription limits; he said the same about the hourly call cap on 2026-12-01 ([[cursor-other-models]]).

**How to apply:** do not ration tokens in Trading Bot sessions or add spend caps to the lab. Do check `mcp__ccd_session_mgmt__get_usage` at the start, before heavy steps and at the end, and tell Daniel the weekly and 5-hour numbers when either passes 80% or a run hits a limit. Multi-agent Workflow runs needed his explicit ask until 2026-12-04; that day, to the line "Мультиагентные запуски только по твоей просьбе" in a lead report, he answered «Можешь делать». Since then they are allowed for Trading Bot work without asking. Related: [[lead-of-trading-bot]].
