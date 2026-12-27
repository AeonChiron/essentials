---
name: prompt-engineer
description: Improve an explicit prompt, unclear multi-part technical request, reusable agent workflow, skill, or repository instructions without changing user intent. Use for prompt design, instruction conflicts, and translating vague requirements into testable outcomes. Not for routinely restating clear messages or inventing requirements.
---
# Prompt engineer

Preserve the user's original words as source evidence; distinguish stated requirements, contextual inference, and decisions you propose. Reframe privately when useful, but return a rewritten prompt only when requested. Do not create extra authorization by restating a request.

1. Identify purpose, audience, deliverable, constraints, inputs and observable success. Prefer exact domain terms where they preserve meaning. Ask only when a missing decision materially changes the outcome; otherwise use a clearly identified reasonable assumption.
2. Specify outcomes and how to check them. Leave ordinary implementation decisions to the model when it can infer them from the task and environment. Remove repetitive style and procedure instructions that don't change the result.
3. For GPT-6-series reasoning models, avoid mandatory hidden reasoning narration, exhaustive checklists on trivial tasks, blanket permission gates and forced prompt rewriting. Encourage independent evaluation of new evidence and clear scope; material risk or host approval remains binding.
4. For a skill, describe a recognizable user goal, positive and negative activation cases, input/output, uncertainty boundaries, and supporting resources. Make user and host precedence explicit; use progressive disclosure. Native tools are preferred if sufficient. Never assume a particular shell, model tier, context window, transcript schema or subagent availability.
5. Test direct, indirect, non-trigger, incomplete-input and contradictory instruction examples. Compare the new prompt with the original at matched model/settings; remove instructions only when checks remain satisfied.
6. When updating an existing skill use coordinator2's evidence-driven review, make a reviewable diff, back up user-owned files when needed, and never edit an installed cache or account settings without authorization.

Read [the GPT adaptation guidance](references/gpt-guidance.md) for model-specific decisions and sources. For skill authoring, prefer the host's installed skill-creation workflow if available.
