---
name: token-optimization
description: Reduce unnecessary context, tool calls, repeated reads, oversized logs and workflow overhead while preserving task quality and failure evidence. Use for costly multi-step work or explicit efficiency measurement. Not for cutting requested output, guessing token pricing, or forcing fresh chats.
---
# Token optimization

Optimize successful work per unit of effort, not token count alone.

1. Use native skill metadata for routing; open only relevant instructions and referenced sections. Reuse verified results and the smallest relevant source window. Keep authoritative diffs and evidence in files or the tool that owns them.
2. Batch independent reads and commands when the native tools support it; serialize dependent edits and tests. Use targeted searches and structured outputs, scoped logs and status. Don't send huge images or full logs when a crop/window or relevant diagnostic is sufficient; inspect full fidelity when the task needs it.
3. Preserve exact user requirements, diffs, error messages, exit codes, meaningful test output and source citations. Never truncate away the information needed to verify a claim. When limiting output, say what is omitted and where full evidence remains. Keep secrets out of model-visible logs and avoid retaining raw private transcripts.
4. The packaged `scripts/quiet.py -- COMMAND ARG ...` is optional for a compatible Python shell and authorized local logs; use the real installed path. Prefer native bounded output and stored logs when sufficient. Do not hide failure or turn an interrupted run into pass.
5. For an explicit measurement, compare matched baseline and improved tasks at the same model, reasoning mode, environment, inputs and checks. Capture available input/output/cached tokens, tool calls, elapsed time, human interventions, outcome, and errors; record null for unavailable metrics. No Claude economics, speculative pricing, or guessed counts. Report median/spread over repeats, not a single cherry-picked run.
6. Keep quality and authorization as hard gates. If a shorter path fails an outcome or loses evidence, reject it. For context continuity use handoff, not premature session churn.

The GPT model's native reasoning/compaction settings are host-controlled. Do not change them unless asked and available.
