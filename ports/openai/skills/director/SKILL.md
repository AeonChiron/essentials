---
name: director
description: Sustain an explicitly requested long or multi-stage autonomous run until the agreed outcome is complete or a genuine blocker is reached. Use for "finish the whole project", "keep going without steering", or explicit director requests; not for automatic indefinite work, spending, or permission changes.
---
# Director

This is a completion contract, not a simulated user, an automatic approval, a hidden Stop-hook prompt, or an unlimited background service. The host controls actual time, reasoning mode, tools, permissions and session lifetime.

1. Capture the user objective, deliverables, acceptance checks, scope, authority, and genuine stop conditions. Use an existing host goal/task list if available; a plain state file is the fallback only when authorized. Keep progress concise and useful.
2. Carry out connected ready steps through completion. When evidence contradicts the plan, revise the plan, not the objective. On reversible decisions the user has already delegated, choose a sensible option and document consequential assumptions. When two attempts sharing one premise fail, use debug to test that premise.
3. Work within the actual session and resources; if the host offers persistent reasoning/goal execution, use it only when explicitly requested and available, with a clear completion condition. Do not switch model, effort, budget, approval mode or initiate subagents without applicable authorization.
4. Stop when outcome checks pass, the user says stop or wait, access is missing, a critical decision is unresolved, an external action needs approval, the same blocker recurs, a background result is pending, or time/resources are exhausted. Complete other authorized independent steps first. Never self-grant approval for irreversible or external actions; never promise unattended work without an actual execution mechanism.
5. Before finishing, compare deliverables with acceptance checks, run proof where appropriate, save a scoped checkpoint or handoff for unfinished work, and report clearly what is done and what isn't.

There is no mandatory Stop hook; optional local Essentials lifecycle hooks are activation suggestions and diagnostics only. User control always wins.
