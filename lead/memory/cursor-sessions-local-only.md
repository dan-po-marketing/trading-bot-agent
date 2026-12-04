---
name: cursor-sessions-local-only
description: "Daniel requires that any Cursor session Claude creates runs on his Mac, never in Cursor's cloud"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 00993f8f-82b2-4fdf-bd0a-5a33cd2f2fa0
  modified: 2026-11-30T23:59:16.455Z
---

When Claude calls a model through Cursor, the session must be created on Daniel's Mac, not in Cursor's cloud. Daniel, 2026-12-01: "только убедись что ты создаешь сессии в курсор не в cloud, а на моем маке. это обязательно".

**Why:** he stated it as mandatory and gave no reason. My reading (not his words): cloud agents are billed and stored differently, and they move his data off the machine.

**How to apply:** use the local CLI (`cursor-agent --print --mode ask --workspace <empty folder>`) or the local bridge on 127.0.0.1:8765, which starts the same CLI. Never start `cursor-agent worker`, a Cloud Agent, or a background agent, and never begin a prompt with `&` (cloud handoff in the interactive CLI). Say in the report which route was used. Related: [[cursor-other-models]].
