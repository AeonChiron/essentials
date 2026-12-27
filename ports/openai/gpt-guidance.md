# Model and runtime adaptation (GPT-6 family)

Reviewed 2026-12-27 against public OpenAI guidance, not undisclosed model internals. GPT-6.3 Astra is the documented flagship reasoning model; the skills are intentionally usable with other GPT versions and reasoning modes. A capability documented for an API does not imply it is available in a given ChatGPT or Codex session.

| Observed/documented behavior | Essentials implementation |
|---|---|
| Stronger sustained reasoning and sensitivity to context | Specify the outcome and evidence; avoid mandatory rewrites, always-on skill cascades and repeated confirmation. Let the model revise its own approach after observed failures. |
| User instructions and skill guidance can conflict | Explicit precedence; identify only material blockers. Continue reversible authorized work before asking. |
| Native tools and progressive skill discovery | Short disjoint descriptions, one lead skill, on-demand references; use native planning, file access, visual inspection, and batch reads rather than emulating them. |
| GPT-6.3 persistent reasoning in supported API modes | Director uses a bounded outcome/stop contract, not Claude-style simulated operator prompts or a forced loop. No promise that a host offers it. |
| Compaction and long context | Memory remains authoritative project state; Handoff preserves exact decisions, paths, checks, and open work. Do not force a fresh chat based on model-specific cache assumptions. |
| Independent judgment and less broad boilerplate | Prompt-engineer and coordinator2 remove unnecessary process instructions, evaluate feedback against evidence, and test before retaining instructions. |
| Strong coding and tool use | Debug gives root-cause and two-strike contracts; Proof records red/green, regression and negative controls. Real tool results, not plausible narrative, determine completion. |
| Different host modes/limits | Never infer a model version, context size, permission, transcript format, tool, price, or execution capability. Record observed usage or null. |

## GPT-6.3 in the ChatGPT and Codex interfaces

The December 11 rollout documents improvements in coding, visual design, and analysis, including analysis of uploaded video where supported. The ChatGPT and Codex model selectors, supported reasoning levels, tools, and permissions vary by account/workspace. In ChatGPT's default picker, changing reasoning can also change the selected model. Treat model and effort as separate variables and record both when conducting an evaluation; do not infer either from a slider position. GPT-6.3 Astra requires Codex CLI 0.177.1 or later when using ChatGPT sign-in. Use the user's actual selected model and avoid unnecessary model switches.

In ChatGPT, prefer available native artifact creation, connector, document, browser, image, and visual-inspection capabilities over invented shell commands. For a visual artifact, assess the actual rendered result against the request, not merely the source or an assistant's description; use video/audio observations only if the host exposes them. In Codex, respect repository conventions, use the workspace and native execution, inspect diffs and run applicable tests. Both share the same behavioral contracts and evidence bar. Tool availability and actual file receipts determine what can be promised. Do not assume a public plugin has the same lifecycle hooks, persistent storage or shell access as a local Codex installation.

## How to choose effort
Use minimal workflow for straightforward tasks; moderate tasks use one skill, complex tasks track deliverables/checks; sustained goals need explicit state and stop conditions. If the host or user sets reasoning effort/model, respect that. If the user asks for optimization, compare the same tasks at matched effort and runtime. Don't change settings yourself as a workflow default.

## Test claims, not branding
A model upgrade can change trigger precision or instruction following. Freeze prompts and acceptance tests, run a native baseline, adapted skills, and optional hooks separately. Test direct, implicit, negative, conflicting and unsupported-capability cases; evaluate actual outcomes and regressions before asserting improvement. No private reasoning traces are needed or requested.

## Sources
- https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra
- https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6-astra
- https://developers.openai.com/api/docs/models/gpt-6.3-astra
- https://developers.openai.com/cookbook/examples/codex/codex_prompting_guide
- https://developers.openai.com/plugins/build/skills
- https://developers.openai.com/blog/eval-skills
- https://help.openai.com/en/articles/6825453-chatgpt-release-notes
- https://help.openai.com/en/articles/20001275-agentic-tools-in-chatgpt
- https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt
