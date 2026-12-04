---
name: no-asks-assume-mobile
description: "Daniel often follows from his phone; do UI-ish steps yourself (Run now, approvals, checks) instead of asking him to click anything"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2ac77ea1-92a1-4ac1-94ad-ef393c05de26
  modified: 2026-10-13T12:52:17.064Z
---

Don't ask Daniel to click, approve or run anything when there's a tool to do it yourself. That covers "Run now" on a scheduled task, re-running a command, and checking a session. He's often on mobile, and nothing in the session tells me which device he's on, so assume he may be on his phone.

**Why:** On 2026-10-13 I told him to click "Run now" and approve a command for the paper-bets daily check. He replied: "Do it yourself I'm on mobile … stop asking me do things when I'm on mobile." I could have done both myself (`run_scheduled_task`, Bash), and the run needed no approval anyway.

Desktop-app scheduled tasks run in a separate session with Remote Control off, so their reports never reach his phone. Seen 2026-10-13: the 10:13 run succeeded and he "can't see automatic update". For updates he must see, run them in the session he reads (CronCreate there, plus PushNotification).

**How to apply:** Before writing any "you need to click/approve X", check whether a tool can do X: scheduled-tasks, ccd_session_mgmt or Bash. If one can, do it. Ask only when it's physically impossible for me, such as a password, a third-party UI with no API, or a payment. Then say it in one line and mark it "needs a computer" if it does.
