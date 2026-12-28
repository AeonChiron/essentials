---
name: bug-free
description: Finds and fixes the real root cause of bugs, failing tests, errors, crashes, or unexpected behaviour without blind guess-and-check edits. Use on $essentials:bug-free, when the person says "debug this" or "fix this bug", when a test or build fails, when a proof check fails, or when something behaves wrongly. Not for proving finished work (proof) or strategic project bottlenecks (consultant). Enforces reproduction before editing, single-hypothesis tests, a two-strike circuit breaker against false premises, and structural fixes that prevent the bug class from returning.
---

# Bug-free

The problem: what the person wrote with `$essentials:bug-free`, or else their last message.

If that is empty, use the failure or error the conversation just hit.

The aim is bug-free: the failure can't be made to happen again, every other place with the same cause is repaired, and nothing that worked is broken.

Most wasted tokens in debugging come from editing code before proving why it broke, bundling three guesses into one change, or patching symptoms at the crash site. This skill keeps every step falsifiable and short.

## 1. Reproduce and isolate before editing

Do not change application code until you have a deterministic failing command, test, or captured boundary output that shows where actual state diverges from expected state.

- Start with the simplest explanation first: check the exact error message, stack trace, recent `git diff`, config/env values, and a working sibling path before exploring deeper theories.
- When a failure crosses process or service boundaries (API, queue, database, build pipeline), log the exact inputs, outputs, and config at each seam in one run to isolate the failing layer before editing.
- When the code and the error don't show which value is wrong, or a first fix failed, look inside the running program instead of guessing or adding print statements. Each case has its own program, and [techniques.md](references/techniques.md) says how to use it:
  - a program or script: stop it at the suspect line and read the real values with the `mcp-debugger` tools
  - a page in a browser: read its console errors and network traffic with `chrome-devtools`

## 2. One hypothesis, one variable

State one falsifiable hypothesis before touching code: *"The cause is X because Y; changing Z will prove or disprove it."*

- Test the smallest possible change that checks that single hypothesis.
- Never bundle two or three speculative edits together.
- If the test disproves the hypothesis, revert the edit immediately before forming the next one.

## 3. Two-strike circuit breaker (attack the premise)

If two fix attempts sharing the same underlying assumption fail the same check, stop editing code.

1. Write down the shared assumption both attempts relied on.
2. Design a direct check of that assumption itself (inspect live state, print the actual runtime value at the boundary, or test the dependency in isolation).
3. Only resume editing once the premise is confirmed or replaced.

## 4. Fix the origin, not the symptom

- Do not add a band-aid guard (`if (!x) return;`, `try/except: pass`) at the crash site unless empty/invalid `x` is a legitimate domain state. Trace backward to where `x` first became invalid and fix it there.
- For data-corruption or invalid-state bugs, apply defense-in-depth at the entry boundary and business logic so refactored callers cannot bypass a single check.
- For async or flaky failures, replace `sleep` / `setTimeout` guesses with condition-based waiting and an explicit timeout.
- Shift left: put the guard at the earliest point that could have caught the bug, such as a type, a schema or a test before the build, not where it crashed.
- When a bug represents a recurring class, promote the lesson up the structure ladder (architecture -> types -> lint/CI -> tests -> docs last). See [techniques.md](references/techniques.md).

## 5. Lock it in and hand off to proof

Call it bug-free only for what was checked, and name what wasn't.

1. Write a minimal red-green regression test that reproduces the exact bug: watch it fail for the right reason, apply the root-cause fix, and watch it pass.
2. Hand off to `proof` to verify the fix fresh against the full agreed checks. If the same `proof` check has now failed twice, promote the proof level to **Big** so a fresh second pair of eyes reviews it.
