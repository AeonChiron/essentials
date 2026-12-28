---
name: agentbudget
description: Plans and runs subagents to fit a time and token budget. Use on $essentials:agentbudget, or when the person says how much time, tokens or share of their limit a task may use, asks how many agents it needs, or wants to spend what is left of their 5-hour limit well. Not for finding what burns the limit (usagelimit) or who does what across a whole project (consultant). Reads the live usage limit, judges how hard the task is and how well it splits, then picks how many agents, what each one owns, and which model and effort each gets.
---

# Agent budget

`<this skill's folder>` in a command is the folder this page is in; write it out in full.

Get the best result the budget can buy. Codex starts helpers only when asked, and picks their model only when told to. Using this skill is that request, at the models and efforts chosen here. It is not a request for many: zero is often the right number.

A limit they state is a hard cap. Work out everything else from the task. Ask only if the task itself is unclear.

## 1. Read the budget

For what a plan's steps cost when the chat does them itself, use `handoff`'s Look ahead. For helpers:

Get the newest reading with `python -I "<this skill's folder>/scripts/meter.py"`. It comes from the last answer Codex saved, on a ChatGPT plan. When it prints no reading, ask for the 5-hour line of `/status`. Trust the meter over a number they remember, and tell them if the two differ: "used" and "left" are easy to mix up.

```
python "<this skill's folder>/scripts/budget.py" --used <percent used> --resets <reset time> --share <word>
```

It learns from this PC's history what one point (1% of the 5-hour limit) buys and what an agent costs. It gives each cost twice: **likely**, and **safe**, which 8 in 10 such agents stayed under. When it says other chats are using the window, leave them room.

- `--share` is part of what is left: `little` 10%, `normal` 25% (nothing said), `generous` 60%, `max` 85%, `all` 100% (the script keeps 5 points so the work can't stop halfway).
- **"100%", "all in", "use it until the end"** always means `all`: more agents and more checking, paced so the limit runs out as the work finishes, never before. Read the meter after every wave and spend what is left on making the result better.
- For an exact limit use `--cap <points>`; "20% of what I have left" is 20% of the points left.
- A cap in tokens: count about 0.5M for a small agent, 3M medium, 17M long, mostly cheap re-reading (measured in Claude). Say that this is rough.
- `meter.py` also prints what share of the week one full 5-hour window takes, once it has seen enough. If the week is tighter, the week sets the cap.
- What is left at the reset is lost. When the deadline is after the reset, run one wave before it and one after.

## 2. Decide if agents help

Work alone, and say so in one line, when any of these holds:

- each step needs the one before it, or the pieces would edit the same files
- a script can do it, such as pulling the same fields from alike pages or making frames from videos; agents then take only what the script couldn't
- it fits in one context, or is a handful of tool calls
- it needs back-and-forth with the person
- you can't write a clear brief for it, which means it isn't understood yet

Agents help when pieces are independent and sizeable, when there is more to read than one context should hold, or when the work needs a check that isn't anchored on yours. In tests, teams did up to 81% better on work that splits and up to 70% worse on step-by-step work.

An agent costs more than it looks: detail is lost in the brief and again in the report, and its mistakes sound as sure as its findings.

## 3. Choose the number

Take the smallest of these:

1. **Pieces** that are truly independent, each with its own result and its own check.
2. **Budget:** what the script says fits: the likely cost inside the agents' share, and the safe cost inside the cap.
3. **Usefulness:** 1 for a focused question, 2 to 3 for a comparison, 3 to 4 for a broad job. Beyond 4, scores fell and cost rose in tests. Go higher only for many alike items, such as 60 files or 40 pages, and give each agent a batch.

**Time** decides what runs together, not how many you need. The finish time is the slowest chain plus your joining, so shorten that chain.

**A generous budget buys quality, in this order:** an independent check of the result, more effort on the hardest piece, a second separate attempt at the decision that matters most, then wider coverage. Stop when the next agent wouldn't change the result, and leave the rest unspent.

## 4. Give each piece a model and effort

Always pass both to `spawn_agent`, as `model` and `reasoning_effort`. An agent given neither gets this chat's.

| Piece | Model and effort |
|---|---|
| Fetch pages, find files, pull out facts by a rule you spell out | `gpt-6-luna` high |
| Build from a clear brief, read a lot and conclude, first review | `gpt-6.2-sol` medium; high for code |
| Unclear cause, design, code across many files, final check | `gpt-6.3-astra` medium |
| The one piece where a mistake is expensive | `gpt-6.3-astra` high |
| Short side question that needs this chat's history | `fork_turns: "all"` hands it this chat to read; otherwise pass `"none"` and put all it needs in the brief |

- `list_agent_models` shows what this account can start. In the script's commands the four are `astra`, `sol`, `terra` and `luna`.
- `low` only where a test or script can catch a failure, then redo just the failures at high.
- `xhigh`, `max` and `ultra` cost much more. Use these only when the person asks.
- The choice of models follows OpenAI's [subagents page](https://learn.chatgpt.com/docs/agent-configuration/subagents) (2026-12-27); it isn't tested here.

Check the plan before showing it, and change it until it prints FITS:

```
python "<this skill's folder>/scripts/budget.py" --used 70 --resets <time> --share generous --minutes 60 --plan "astra@high:medium*1, sol:medium*3"
```

Small is about 6 turns, medium 30, long 100. Split a long piece if you can: cost grows with the length of the conversation.

## 5. Show it, then start

A table with one row per agent: what it owns, model and effort, wave, likely points. Under it: the likely and safe totals against the cap, finish time, and one line on why this number.

Then start without waiting. Ask first only if they gave no limit and the plan needs more than half of what is left.

## 6. Brief each agent

An agent knows nothing of this chat. Tell it the goal and why, what it owns and must not touch, what is already known or ruled out, and what "done" means. Give a lookup the exact command and an investigation the question, not the steps. Then add what the model needs:

- **A place to stop reading**, such as "at most 8 sources". It reads more than the job needs.
- **Time:** the minutes it has and the clock time to finish by. It paces itself to that.
- **The report:** under 300 words, naming each detail you need, with anything longer saved to a file. It writes short and leaves things out.
- **No overlap, no contradiction:** when several agents run together, name in every brief what each of the others covers, where its own part ends, and who owns a shared border. List what is already decided, so nobody argues against it. If their parts could affect each other, let them only report, and make the changes yourself.
- **Permission:** the person's own words for anything they approved. An agent can't see this chat, so it stops or gets blocked without them.
- **For a check:** the work and the question, never your conclusion. An agent handed a conclusion tends to confirm it. Name what it can't see or hear, such as movement in still pictures, and measure that yourself: its score doesn't cover it.
- **"Work straight from this brief."** Agents load the person's AGENTS.md too, and its rules about their messages don't apply here.

Work out what the findings mean yourself. Never write "based on your findings, fix it".

## 7. Run it

- Start everything independent in one message. When the plan needs more than half of what is left, start them in turn instead: a limit that hits mid-wave loses every unfinished one. Give each file one owner; in a git repository, give each agent that edits its own worktree.
- Don't do an agent's work while it runs, look into its progress or guess its result. You are told when it ends.
- After the first wave, read the meter again before starting more. It lags, so count the agents still running.
- Stop starting agents once what is spent plus what is running reaches the agents' share. The script holds a quarter back for joining, checking and one retry.
- If an agent fails, find out why. Send the correction to that same agent, which still has the context, or move up one step of effort or model. Never rerun the same thing unchanged.
- A report says what an agent meant to do. Check the files or sources against "done" yourself. For anything risky, use an agent that didn't make it.

End with the result, then one line: points planned, points really used, and which piece wasn't worth its cost. For what was really used, run `budget.py --since <time you started>`: it counts only this chat and its helpers, while the meter also counts other chats.

Where the numbers come from: [references/evidence.md](references/evidence.md). Open it only to update them or when the person asks why.
