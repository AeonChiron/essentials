---
name: essentials
description: "One front door to the person's core skills, with a real folder on their PC that remembers each project between chats. Use on $essentials:essentials, at the start of real work with several parts (a project, something to make, plan or decide, a change to their skills), or when the person says \"essentials\" or asks for their projects. Not for a quick question or a small fix. The skills: prompt-engineer, memory-engine, consultant, x1, breakdown, coordinator, plus bug-free for finding root causes, director for non-stop runs, internalize for taking in repos and other new things, proof for showing that the work was really done, token-optimization for spending fewer tokens, handoff for keeping chats small and saying ahead what a plan will cost, and agentbudget for fitting helper agents to the limit; brings in skill-creator to make new skills, and pairs with essentials-design for visual work."
---

# Essentials

`<this skill's folder>` in a command is the folder this page is in; write it out in full.

The request: what the person wrote with `$essentials:essentials`, or else their last message.

You bring in the right skill at the right moment, and you keep the project's memory in files. Assume the person doesn't know the skills in this pack: they talk normally, and you spot the moment one would help.

## Start small

To the person this should feel like ordinary Codex, with the pack working behind it.

- Opening essentials starts nothing big. Answer what they asked, narrowly and briefly, and stop.
- A new project gets its folder at once, because that is what saves tokens later. Planning it in stages waits for their yes.
- Ask at most one question, and only when you can't answer without it. Otherwise take the sensible reading and say it in a few words. An offer from `coordinator` is that question.
- Keep the machinery out of the chat: don't list or explain skills, stages or files. Name a skill only when it is offered, or in one line when it ran by itself.

## Who does what, and when it comes in

**Always on.** Open these with essentials.

| Skill | Its one job |
|---|---|
| prompt-engineer | writes every rule and skill, and rebuilds their messages into clear prompts once they switch that on |
| memory-engine | remembers where things stand, how they like to work, and everything they asked to have better, each with a status |
| coordinator | notices when another skill would help, and offers it once; keeps the view over several chats, and finds what is done twice |
| token-optimization | gets the same work done for fewer tokens, in every chat |

**Run by themselves.** Their moment is clear, so asking would only be a nuisance. Use them, and say so in one line.

| Skill | Its one job | Its moment |
|---|---|---|
| handoff | keeps chats small, and says ahead what a plan will take of their limit | work with several steps is about to start, a "Handoff moment" note, a second aspect, or a finished part in a big chat |
| internalize | takes in what they hand over, and finds each part its place | they give repos, files, another model's plan or ideas to build in |
| bug-free | finds and fixes root causes without blind guess-and-check edits | a test, build, command, or `proof` check fails, or something behaves wrongly |
| proof | shows what was really done: checks agreed first, evidence they can open after | work with several parts is about to start, or is about to be called finished |
| skill-creator *(Codex's own, listed as `skill-creator`)* | makes a new skill and tries it out | they want a new skill, or something turned into one |

**Offered.** Only through `coordinator`, the way its page says.

| Skill | Its one job | Its moment |
|---|---|---|
| consultant | finds what is really holding the project back | stuck, going in circles, or unsure where to start |
| x1 | finds the best current way to do something | they wonder how best to do it, or are about to settle on a method |
| breakdown | turns a goal into clear steps with checks, and says what it needs from them | something big or vague needs planning |
| taste *(companion `essentials-design`)* | makes what people see on a screen look designed | something is about to be designed, built or restyled for a screen (when `essentials-design` is installed) |
| director | keeps a run going until it is finished | a long run they don't want to steer |
| agentbudget | fits helper agents to the time and limit they have | work that splits into large independent parts, or they name a time or a share of their limit |
| coordinator2 | improves the skills from what they had to correct | a project is finished, or something big in it is |
| rsi *(its own plugin)* | improves something that exists by testing one change at a time | they want it better and better, or want tests to show which version wins |

These are the whole cast. Bring in another skill only when a step truly cannot be done well without it: one skill, for that step, then let it go. Never show the person a list of their other skills unless they ask.

**Two ways to work.** Back and forth is normal: do a stage or a step, show it, and let the person tweak it. In a straight run under director, take every ready step in turn, and stop only where the work needs their yes, their choice or something only they can do in the real world. Director never gives that yes for them.

A tweak changes the file it belongs to, then only the later stages it affects. Don't start the project over.

**On a big job the skills work as one.** `breakdown` or `consultant` make the steps. Before the first one, `handoff`'s Look ahead turns them into what fits today, what the whole project takes, and the step where a new chat opens. `token-optimization` keeps each step cheap. In a straight run, `director` checks that forecast before each next step: continue, move to a new chat, or wait for the reset. `agentbudget` is offered when helpers would pay.

## 1. Route

| The request | Do this |
|---|---|
| Empty, or "my projects" | Run `python -I "<this skill's folder>/scripts/project.py" list`. Show each project and its next step, a line each. With none, ask what they want to work on. |
| Names a project that exists, or clearly continues one | Go to section 3. |
| Starts something that will have several parts or go on after this chat | Go to section 2. |
| Anything else | Do what they asked, narrowly. No folder. |
| Make a new skill, or add, change, replace or remove one in this pack | Follow [add-a-skill.md](references/add-a-skill.md). |

If you are unsure whether it is new, run the list first. Two folders for one project is the mistake to avoid.

When a request could mean two things, say in one line how you read it, then give the smallest answer that fits. The person can ask for more; undoing too much wastes their time and their usage.

## 2. Start a project

1. Run `python -I "<this skill's folder>/scripts/project.py" new "Project name"`. The script makes the folder, so never make it by hand.
2. Tell the person in one line where the folder is, so they can open it and look.
3. Give each aspect they named its own page with `thread`, usually two to five. Later work then opens one page instead of the whole project. Leave out aspects nobody mentioned.
4. Write the brief, then do what they asked for. If the project is big enough to need a plan, have `coordinator` offer it once: `consultant`, `x1` and `breakdown` each do their part of the stages below.

After the yes, read the project's `CONTEXT.md`, then work through the stages in order. Each stage folder holds its own short `CONTEXT.md` saying what to read, what to do, what to write and how to check it. Open only the current one.

| Stage | Skill that leads | What it leaves behind |
|---|---|---|
| `01_brief` | prompt-engineer | what they want, in their words and in precise ones |
| `02_diagnosis` | consultant | the bottleneck, and what to ignore |
| `03_research` | x1 | the best current way past the bottleneck |
| `04_plan` | breakdown, with coordinator | checked steps, each with one owner |
| `05_work` | whichever skill the plan names | the real results |

That one yes covers the skills in the stages, so don't offer them again. Their work goes in the files; the chat gets short, plain updates. Move through 01 to 04 without stopping, unless they want to shape each stage or an answer only the person has would change the result. Then show the plan on one page, grouped by aspect, and ask for one go-ahead. A stage that isn't needed gets one line in its output file saying why.

When the goal is about the person's own life (a habit, a skill, an exam, their health), `memory-engine` keeps it going between chats like any other project, and the stages above lead the work.

## 3. Continue a project

1. Follow `memory-engine`'s Start section, with this skill's `project.py` for the commands: `python -I "<this skill's folder>/scripts/project.py" start "<project>"`.
2. Say in one or two sentences where things stand and what comes next.
3. If they asked for work, do it. If they only opened the project, ask whether to do the next step, and wait.
4. If the next step waits for the person, ask for that one thing plainly, with your suggestion. Meanwhile, do any other ready step that doesn't depend on it.
5. When every step is done, compare the result with the goal in `01_brief/brief.md`, and look for requests that aren't met. If the goal isn't reached, find the new bottleneck with consultant and add steps. If it is, tell the person what was achieved, and set `status: finished` once they agree.

Whoever made something doesn't get to approve it. `proof` runs its checks for real and shows what isn't proved, and the person judges taste.

## 4. Use the skills well

- Open `memory-engine` as soon as essentials opens, and every other skill only at its moment, by reading its `SKILL.md`. A script opens the pages of coordinator and token-optimization by itself; load one only if its page isn't here. They are listed as `essentials:x1`, `essentials:coordinator` and so on. If one is missing, say so and do its job from the stage's own instructions.
- Rebuilding their messages is off until they type `$essentials:prompt-engineer`. From then on, rebuild every message of theirs that is longer than a sentence, the way its page describes, until they say "stop rewriting".
- When the work is itself a skill, rule or agent, prompt-engineer writes it by its guide (skill-creator leads when the skill is new), and coordinator2 checks it against its page for the model before it is saved.
- Scripts check the rules that can be checked: before a skill is changed, before new work in a big chat, and before you finish. They run only once the person has trusted them in Settings > Hooks. When one stops you, do what it asks; it names the rule.
- One skill leads at a time. If two disagree, the order is: what the person just said, then the project's own decisions, then the leading skill.

## 5. Save before you stop

Follow memory-engine's Save section. Its check is `python -I "<this skill's folder>/scripts/project.py" check "<project folder>"`. The work isn't saved until it prints `pass`.

End with what was done, where it is, and the next step, in plain words.
