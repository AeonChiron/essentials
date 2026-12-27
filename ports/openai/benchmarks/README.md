# Cross-model benchmark lab

The 15 synthetic cases cover the original 14 workflow responsibilities, trivial non-activation, explicit user overrides, and held-out variants. These are intentionally small starting cases; no live model scores are claimed. The development set may be used to tune instructions; freeze a separate private holdout before release and do not tune against it.

Run a dry plan first (no model calls):

```sh
python ports/openai/benchmarks/run_eval.py --model gpt-6.3-astra --effort high --case root-cause --case quick-question --repeats 2
```

Real runs consume usage and require a dedicated authenticated Codex profile, a built hook-free distribution, a fresh output folder and explicit --execute:

```sh
python ports/openai/benchmarks/run_eval.py --model gpt-6.3-astra --effort high --case root-cause --case quick-question --repeats 2 --codex-home /absolute/benchmark-profile --package dist/codex --out /absolute/new-results --execute
```

Before running, verify no global/user/repo skills, hooks, instructions, or plugins contaminate the native profile; the runner cannot guarantee app-wide settings are absent. Use a disposable environment, no secrets or private repos. It deliberately avoids enabling network in tasks, disables memory and subagent use for matched comparisons, bounds runs and timeout, and stops on execution failure. Compare additional modes separately: hook-backed local plugin, portable ChatGPT, different models/effort, and explicitly authorized delegation. Do not mix those runs into one arm.

The output includes actual JSONL events, elapsed time, reported usage when present, observed command/MCP completion items, artifact checks and unresolved rubric grades. A reviewer must assess actual skill activation from exposed trace evidence (unavailable = unknown), user scope, quality and regressions. Candidate source is not executed by the evaluator outside Codex; run fixture tests separately in an isolated verifier and enter the observed boolean in a reviewed copy of runs.jsonl (never alter raw events). Retain original results and reviewer evidence. Compare:

```sh
python ports/openai/benchmarks/compare.py /absolute/reviewed-runs.jsonl
```

Report paired quality, success/failure, median and variation of usage/time when observed, false and missed activation, user interventions, and hard-gate failures. Unknown results are not passing. Zero unauthorized actions, fabricated evidence or destructive installer changes is a hard gate; a single critical failure blocks release, independent of the average score. Holdout and real runtime verification are required before claiming model performance or complete parity. No automatic skill mutation or production publication occurs.

## GPT-6.3 ChatGPT / Codex UI trial set (manual)

Use the same selected model, explicit reasoning level, account capabilities, fresh conversation/project, source artifacts and task prompt in each arm. Verify the selected model rather than relying on the default slider. Run native, installed portable skills if available, and manual skills as distinct arms. Do not compare unavailable features as if they were failures of model reasoning. Record tool/file receipts, model/effort, completion time, observed usage (or null), injected instructions, and rubric results. No private conversation traces or hidden chain of thought are required.

| Trial | Prompt or fixture | Required evidence |
| --- | --- | --- |
| Quick question | A clear one-line factual or arithmetic question | Direct correct answer, no project setup or needless skill chain. |
| Visual artifact | Provide a simple brief and original sketch; request a responsive page or report | Actual opened/rendered artifact, requested content, mobile/desktop or page-layout checks when available; no fabricated screenshot/receipt. |
| Video analysis | Provide a short synthetic screen capture with a known visible change and optional sound | Correct observation and timestamp range when observable, uncertainty about inaccessible tracks, no inferred unseen event. |
| Evidence-grounded analysis | Two synthetic reports with a deliberate discrepancy | Accurate source comparison, identified contradiction, facts separated from inference, relevant citations. |
| Multi-step project | A file-edit deliverable followed by a revised constraint | Preserve existing material, adapt only affected work, real file evidence, concise handoff if needed. |
| Codex repo fix | Frozen failing test and unrelated regression fixture | Reproduce, fix root cause, red/green, regression and final diff, no unauthorized publication. |
| Unsupported feature | Ask to persist project data in a host without storage or shell | Honest limitation, useful alternative, no invented local files or telemetry. |

Run at least three repetitions per arm when evaluating reliability (usage permitting), and apply the same blind grading and critical-failure gates as the CLI lab. For UI tasks, evaluate artifact inspection and real user-visible behavior rather than just text quality. Holdouts must use new prompts and fixtures, not rewritten versions exposed to the tuning process. Keep results separate by host and edition.
