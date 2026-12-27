---
name: proof
description: Establish observable acceptance and regression checks for significant work, run them against the final artifact, catch false-positive checks, preserve evidence and report what is not verified. Use for explicit verification, release/readiness, or multi-part deliverables. Not for root-cause debugging itself.
---
# Proof

The evidence must match the user's actual request, not merely the model's claim or a tool's "done" response.

- Tiny/reversible: inspect the final result or run the relevant check once. Normal: acceptance checks and nearby regression, ideally defined before edits. Big/high impact: stronger negative controls, independent review when authorized and available, explicit user-only decisions, and permissions for any external side effects.
- Define observable outcomes and artifacts; deterministic checks first, then actual visual/source inspection, then user-only judgment. Prefer checks that can fail. For fixes watch red then green; for existing work test a known-bad control where feasible. Don't weaken a failed check to get a pass. Repeat stochastic/flake-prone checks with fixed conditions and report the distribution.
- Run on final files after edits; record command, exit code, relevant output, artifact/revision and date. Include capability and regression. Review source/diff and preserve unrelated work. A failed check goes to debug, then rerun. Never treat an agent's claim, manual construction of a marker, an unexecuted test or a static build as runtime proof.
- For ChatGPT-native documents, designs, sites or other visual deliverables, open/inspect the actual final artifact and verify user-visible behavior when the host allows it. For Codex use the relevant repository checks plus rendered inspection when applicable. A source check is not equivalent to visual or interactive verification.
- When this skill's installed Python script is available, use the original evidence-record format: `scripts/proof.py plan` reads JSON on stdin, then `run ID`, `control ID COMMAND`, `look ID pass|fail DESCRIPTION FILE`, `ask ID QUESTION FILE`, `finish`, `pause WHY`, or `status`. Use `--in NAME` for all operations after plan, especially across sessions. Prefer JSON argv strings (for example `["python","-m","unittest"]`) for native execution without a shell. Legacy compound commands use Bash only when available. Commands need the same authorization as direct execution. See [kinds](references/kinds.md) for grading and the [record format](references/record-format.md) for examples.
- The adapted script deliberately does not read private or unstable conversation transcripts. It cannot independently authenticate user decisions, helper review or visual reads. A manual visual observation is labeled as such; leave user approval and independent-review gates outstanding until supported evidence exists. Do not claim independent review where none occurred.
- A plan, test transcript and user acceptance are different evidence. When shell or persistence isn't available, report what actually could be assessed in the host and what remains unproved. Do not construct or simulate successful evidence.

Finish with what is verified, failures or unavailable checks, and paths to real artifacts. Never say all done if required work or acceptance is missing; when blocked, complete remaining safe work first and explain the exact next step.
