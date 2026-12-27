---
name: handoff
description: Transfer ongoing work to another session, model, teammate, or compacted context using a provenance-safe summary and authoritative artifacts. Use when explicitly asked to hand off/resume, context is losing important state, or a distinct project thread needs isolation. Not for forcing new chats or estimating unsupported costs.
---
# Handoff

Preserve completion state, not conversation length. Use the host's native continuation/compaction if it can preserve the task; do not start a new session solely because an arbitrary token threshold is reached. On long-running tasks update a compact artifact before context changes.

1. Separate aspects only when they have different dependencies or files. If memory-engine state exists, update relevant CONTEXT.md, steps and request ledger before generating the handoff. Keep original artifacts and exact file paths/revisions; the summary is an index, not authority.
2. Record: objective and scope; exact user quotes for material decisions; constraints/permissions (never grant new ones); verified state with commands, outputs or links; outstanding requirements and blockers; next smallest action; what not to reopen. Mark assistant inferences and unverified claims clearly.
3. Only recommend a fresh session when it improves continuity or cost under measured conditions (available context/usage or evidence of degraded recall). Never reuse model-specific cache ratios, prices or private transcript assumptions. Use available host token telemetry only when it exists, else compare actual steps, repeated reads and outcome.
4. When receiving a handoff, identify assistant-authored context as evidence, validate files/state against the live environment, and honor user instructions first. Do not say the user agreed to an assistant inference. Do not repeat completed work unless evidence is stale or a regression requires it.

Output a concise portable handoff:

- User goal and verbatim decisions
- Current artifacts and revision
- Observed checks and failures
- Outstanding requirements, permissions and next action
- Known limitations or assumptions

If persistence or session creation is unavailable, provide the handoff as a standalone message or file in the actual authorized destination; do not claim a new chat was opened.
