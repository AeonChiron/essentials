---
name: breakdown
description: Factor a complex goal, vague step, project or reusable protocol into concrete dependency-ordered actions with observable checks and genuinely missing decisions. Use when planning or decomposing is requested, or a multi-part task needs structure. Not for quick fixes or choosing a strategic bottleneck.
---
# Breakdown

Inspect the real task and relevant files first. Small tasks need just a few steps; full breakdown only where complexity or risk earns it.

1. Go up to the actual outcome. If the user's route is unsettled, consider what they want it to achieve, alternative routes and tradeoffs. If settled, skip this.
2. Go down: split into results covering all requirements, then into actions that each have an owner, required inputs, dependency and observable done condition. Stop splitting when each step is unambiguous and testable. Don't invent steps that depend on missing facts; make obtaining the fact a step.
3. Walk through the workflow to expose missing artifacts, access, constraints, dependencies, assumptions and real risks. Test the most consequential uncertain premise early. Separate what can proceed from what genuinely blocks.
4. Order work by dependencies; parallelize independent work only when useful and supported. Use the host's plan/task list if available, avoiding duplicate planning files. For durable projects, use existing steps.json or equivalent.
5. Deliver plan, acceptance checks, assumptions, and exact user decisions needed now versus later. If asked for a plan only, stop there. If asked to implement, continue with authorized ready steps; don't require a second yes merely because a plan was made.
6. For a framework/protocol, define activation, inputs, actions, checks, failure recovery and stop criteria. Test on a representative real example if possible and distinguish untested suggestions.

Before finishing check that every material requirement has a step, the checks could fail, and no extra step has been introduced just for ceremony.
