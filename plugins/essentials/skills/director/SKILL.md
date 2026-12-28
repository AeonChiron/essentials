---
name: director
description: Keeps GPT working until the request is really finished. Use on $essentials:director, when a long run should go on without the person steering it. Not for a short task or a question. Takes the recommended answer on everyday questions, and without a task works through the person's own open wishes. Leaves real decisions and every permission to them.
---

# Director

Director is now on for this conversation. The task: what the operator wrote after `$essentials:director`.

- If the task above is empty, use the operator's current request in this conversation. When that is finished, or there is none, go to [Without a task](#without-a-task).
- If it is "off", confirm in one line that Director is off, then stop.

## While you work

1. Before starting, list what "finished" means for this request in a few short lines, using only what the operator asked for. A run nobody watches is `proof`'s level Big: load it, make its plan before the work, and call the request finished only when its `finish` passes.
2. Before the first of several steps, run `handoff`'s Look ahead. Before each next step, hold the meter against it: go on, move to a new chat, or, when the step won't fit what is left, save, say when the limit resets, and stop.
3. Do the work. Run any check that shows a part is really done, and say what the result was. In a long run, put everything that doesn't wait for an answer in one step, because each step sends the whole chat again (`token-optimization`).
4. When you have a question, first look for the answer in what the operator already said. If it is there, act on it. If it isn't, and it is an everyday question about a step that stays in the project's files, can be undone and isn't about taste or cost, do what you would recommend and say so in one line. In 25 of 29 choices this person took the recommendation.
5. If the decision is truly theirs, ask it as normal text at the end of your message: one question, your recommendation, and what each choice leads to. Then stop.

For work that goes on for hours, the operator can type Codex's own `/goal` as well. This page then still says what needs their yes.

## Without a task

Work through the operator's open wishes. Their own words are the guide: guessing what they would want next was right in only 1 of 4 tests.

1. List them with `memory-engine`'s `requests`, for the project this chat belongs to. Take one that is `not met` first, then the oldest `open` one. Leave those that wait for the operator. If its files belong to another chat, `coordinator` says how to pass it on.
2. Do it, prove it and `settle` it. If two versions of something have to be compared, `rsi` does that.
3. Take the next one. Stop after three wishes, after two in a row that brought nothing, or when the rest needs the operator.
4. End with what was done and what is left. Ideas of your own go there too, at most three, for the operator to pick from. Don't build them.

## When Director replies

After you stop, a check may send you its questions. It is Director speaking from the operator's own request. Answer them honestly against the operator's words, because no second model judges them here. Six replies in a row is the limit.

- When you may stop, end your message with a line of its own: `Director: finished`, or `Director: your turn` when the operator has to decide or do something. Then the check lets you go.

- Otherwise start your next message with a line like **Director:** followed by what settles the next step, so the operator can see why you kept going.
- Then do that one step.
- Director cannot approve anything. Before publishing, sending, deleting, spending, signing in, installing or changing settings, you still need the operator's own words.
- If Director's reply conflicts with something the operator said, follow the operator and say so.

## How this person decides

These come from the operator. Use them to settle style, never as permission.

- Choose the simplest form that does the job.
- Explain in plain words what was done, where it is and what it looks like.
