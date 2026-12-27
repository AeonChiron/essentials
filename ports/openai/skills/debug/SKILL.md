---
name: debug
description: Reproduce a bug, failing test, build, crash or unexpected behavior, isolate one falsifiable root cause before editing, and lock the fix in with a regression check. Not for merely verifying completed work or diagnosing a strategic bottleneck.
---
# Debug

Use an observed failure, not a hypothesis disguised as a fact. Honor user scope and repository instructions.

1. **Reproduce and isolate.** Capture the smallest failing command, test or boundary output showing expected versus actual state. Inspect the exact stack, nearby tests, recent diff, environment and working sibling path. Across service boundaries follow real inputs/outputs. If live reproduction is blocked, gather what can be observed and report the limitation; never pretend to have reproduced it.
2. **One hypothesis, one variable.** State a falsifiable cause, supporting evidence and a test. Test the smallest relevant change. If it fails, revert only your speculative change, preserving user edits, before forming a new hypothesis.
3. **Two-strike circuit breaker.** After two attempts on the same premise fail, stop changing code. Identify the shared assumption; inspect runtime values or isolate the dependency to test that assumption directly. Resume only when confirmed or replaced.
4. **Fix origin, not symptom.** Trace bad state to its first cause. Set proper boundary validation for corrupt inputs and condition-based waits for timing faults; avoid swallowing errors or broad speculative changes. Prefer the smallest structural fix, with architecture/types/lint/tests as appropriate.
5. **Red/green.** Add or reuse a regression check that fails for the correct reason, then passes after the fix; run nearby regression checks and inspect the final diff. If a repeated proof check fails twice, consider independent review only when supported and authorized.
6. Use actual native diagnostics (shell, test runner, debugger, browser inspection) when available. [Techniques](references/techniques.md) describes optional diagnostic methods. No need to install a tool when the host can already inspect the boundary. If the expected check cannot run, give exact failure evidence, not a completion claim.

Pass the observed checks and any remaining uncertainty to proof; finish the requested fix rather than stopping at diagnosis unless asked for diagnosis only.
