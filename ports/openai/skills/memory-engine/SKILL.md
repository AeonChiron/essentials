---
name: memory-engine
description: Preserve durable project facts, decisions, requests, sources, dependencies, and completion evidence across sessions; resume from existing state or organize research when persistence is useful. Not for one-off questions, automatic personal profiling, or collecting chat transcripts.
---
# Memory engine

One canonical project state, kept outside the conversational context when permitted. Reuse existing records; do not copy the entire conversation or create competing sources of truth. Explicit user instructions and host permissions take precedence.

## Locate and resume

Find the named project in the approved workspace or existing durable location. Read CONTEXT.md, relevant approved lessons, steps and only the referenced notes. Distinguish user words (`said` with quote), observed evidence and assumptions; never convert a handoff summary into user authorization. Recheck relevant completed dependencies before relying on them.

If this skill's installed scripts and Python are available, locate `scripts/memory.py` relative to this SKILL.md. Use Python 3.10+ with `-I`; keep the same working directory or explicit absolute PROJECTS_HOME for the whole project. Default is .essentials/projects in that working directory, not a scan of the user's home.

| Need | Command |
|---|---|
| Projects, start/continue | list; new "Name"; start PROJECT [THREAD] |
| A fact or answer | look PROJECT words |
| Separate aspect | thread PROJECT "Title" "what it covers" |
| User request | request PROJECT "part" "what they want" ["their words"]; requests PROJECT [part] |
| Resolve with evidence | settle PROJECT ID done FILE ["words showing it"]; or not-met / dropped / open with reason |
| Step | brief PROJECT STEP; recheck PROJECT STEP pass/fail "observed result" |
| Save source | topic PROJECT area/subject "what it covers" |
| Check project | check PROJECT |

Use the Essentials project script for its five-stage projects. The original plain-file formats, indexing, request ledger, step dependencies, and proof integration are preserved. Older shared Projects may be used only after the user selects their root; do not migrate or overwrite them automatically. See [formats](references/formats.md), [do a step](references/do-a-step.md), [keep an answer](references/keep-an-answer.md), [change a fact](references/change-a-fact.md), and [after a mistake](references/after-a-mistake.md).

## Save

Record material decisions and requested corrections when they affect ongoing work. Preserve original sources; one fact has one home. Keep notes narrowly scoped, split long files, cite the saved source, distinguish history from current state. Log requests as done only with actual evidence. Update CONTEXT.md, relevant steps and log; run check after changes. Do not store secrets, unnecessary private details, or unapproved permanent preferences. Do not assume today's unrelated project needs a recheck.

No Stop hook or transcript parser is assumed. Save explicitly before handoff; if shell or persistence is absent, use supported project files or provide a short copyable state artifact for the user, state the limitation, and don't say it was saved. Never mark a blocked or not-run step complete.
