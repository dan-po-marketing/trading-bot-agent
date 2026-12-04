---
name: cursor-other-models
description: "How to call non-Fable models (Gemini 4 Neon, Grok 4.7) through Cursor from this Mac - the click-only desktop recipe that worked, the broken CLI and bridge routes, model and effort naming, the Fable-only hourly cap"
metadata:
  node_type: memory
  type: reference
  originSessionId: d613dbff-7922-4f2f-8215-6f648b4008d8
  modified: 2026-12-03T23:21:30.253Z
---

Three routes to a non-Fable model through Cursor. Only the third worked on 2026-12-01.

1. **Cursor CLI.** `cursor-agent -p --mode ask --model <id> --trust --workspace <empty folder> "<prompt>"`. Worked on 2026-11-22 and 2026-11-24. On 2026-12-01 its login was empty ("Authentication required"; `cursor-agent status` still said "Logged in" from a stale config). Check with `cursor-agent models` before planning on it.
2. **Bridge.** launchd job `com.endless.cursor-api-proxy`, code in `~/.local/share/cursor-api-proxy`, port 8765, `POST /v1/chat/completions`. It passes the desktop app's stored session to the CLI. With Cursor desktop 3.29.9 that stored value is no longer accepted, so `GET /v1/models` returns HTTP 500 "Authentication failed". Last successful call 2026-09-28. Restarting the job (done with Daniel's yes) did not help.
3. **Cursor desktop app through computer use, clicks only.** Daniel's fallback: "если мост не работает, тогда через computer use зайди в приложение и создай новые локальные сессии. логина не будет, я же написал" (2026-12-01). Never bring him a login link.

**The click-only recipe (two models, two rounds, all four sessions answered on 2026-12-01):**
1. Make a folder per model under `/Users/Shared/` (path without the user name) with `AGENTS.md` (the standing task: read `pack.md`, write `answer.md`), the pack, and `start.md` holding one markdown link: `[Start](cursor://anysphere.cursor-deeplink/prompt?text=<url-encoded short prompt>)`.
2. Open it: `/Applications/Cursor.app/Contents/Resources/app/bin/cursor --classic <folder> <folder>/start.md`.
3. In that IDE window click "Preview" (top right of the editor), click the link, click "Create Chat". The prompt lands in a new chat, unsent. Background clicks (`app_click`) are enough.
4. Model: a new chat takes the last model used anywhere in the app. Changing it needs hover, so `request_full_control` (Daniel must approve at the Mac): click the model name, hover "Model" and pick it, hover "Effort" and pick "Extra High" (the top level). Grok 4.7 has a "Fast" toggle ("significantly faster but consumes more usage"); I turned it off.
5. Click the Send arrow (a background click works). The chat runs in Agent mode on the Mac and writes the answer file into the folder. Proof of what it did: `~/.cursor/projects/Users-Shared-<folder>/agent-transcripts/*/*.jsonl` lists every tool call.
6. For a second round, create the drafts while full control is held (a draft keeps its own model), release control, rewrite `AGENTS.md` for the new task, then send each draft with a background click. Cursor reads `AGENTS.md` at send time.

**Update 2026-12-04: the app is now called Grok Build, and the recipe changed.**
- Docs moved to docs.grok.com; deeplinks keep the `cursor://anysphere.cursor-deeplink/...` scheme and have no model parameter.
- **GPT-6.2 Astra is paywalled:** sending with "GPT-6.2 Astra 1M Max" answers "not included in your weekly usage. Buy credits or switch to a Grok model". I did not buy (a purchase is Daniel's alone). The banner's "Switch Model" button switches to "Grok 4.7 High Fast" and sends at once. Only Grok models are surely included.
- **Use the Agents window ("Grok Build Agents"), not the IDE window.** In the IDE window a click on the preview link is delivered as AXPress and does nothing. In the Agents window: click "New Agent" next to the repo name in the sidebar (workspace preselected, location "This Mac"), open the right panel (top-right toggle), "+" then "File", pick `start.md` under Recents, click the link, then "Create Chat". After "Create Chat" re-check the workspace name above the box: it can fall back to the default.
- **Model list:** click the model name, then the ">" of the "Model" row; entries carry their own settings ("GPT-6.2 Astra 1M Max", "Grok 4.7 Extra High"). This worked without full-screen control only while clicks were delivered as "raw input".
- **The route is fragile:** once the window's accessibility tree is populated (it happened after the first dialog), the tool sends AXPress instead of raw clicks, and then the submenus, the link and the message bubble stop reacting. A second chat in the same sitting failed for this reason. Typing and keys stay blocked at tier "click".
- **Full-screen control cannot be approved from the phone:** when Daniel works over Remote Control, `request_full_control` is refused unless he turned on the phone switch in the desktop app's Remote Control settings.
- Grok 4.7 High Fast answered a 290 KB pack in 9 minutes.

**What to expect.** Gemini 4 Neon Extra High answered in 7-10 minutes. Grok 4.7 Extra High took 15-20 minutes and its first attempt died with "Agent stopped retrying: the connection was interrupted repeatedly"; a click on "Resume" in that banner fixed it. A model may keep editing its answer file for a few minutes after it first appears, so wait for the size to settle before copying.

**Limits of computer use on Cursor.** It is granted at tier "click": left-clicks only, no typing, keys, right-click, drag or menu bar, and `request_access` must be called twice in the same turn. Hover submenus and the native Open dialog need `request_full_control`. Nothing works while the screen is locked, and it locks a few minutes after Daniel leaves: right after he unlocks, run `caffeinate -d -i -u -t 14400` in the background and kill it when done.

**Naming.** CLI ids carry the reasoning level as a suffix: `gemini-4-neon-low|medium|high|xhigh`. In the desktop app the levels are Low, Medium, High, Extra High, per model.

**The 3-calls-per-hour cap is Fable-only.** `FABLE_LIMIT = 3` in `src/lib/fable-ledger.ts`, applied only when the model matches `^claude-fable-`. It does not limit Grok or Gemini. On 2026-12-01 I wrongly wrote it into a prompt as a limit on them; Daniel told me to remove it.

**Do not inspect credential stores.** Commands that touch the keychain or analyse the token were denied by the permission layer on 2026-12-01. Allowed checks: `cursor-agent status`, `cursor-agent models`, the bridge's `/health`.

**Sessions must be local.** Never use `cursor-agent worker`, Cursor Cloud Agents or the "Remote" run location; see [[cursor-sessions-local-only]].

**How to apply:** `~/agent-hub/credentials/credential-map.yaml` marks the bridge key and the Cursor session "Do not use from Claude Code"; AGENTS.md allows the bridge only when Daniel explicitly asks for the bridge or Cursor. Never print the key. The bridge is shared with Codex and Hermes: do not restart it without Daniel's word.
