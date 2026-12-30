---
name: memory-engine
description: Remembers a project between chats in plain files on the person's PC - what is true now, what to do next, settled answers with their saved sources, and lessons they approved. Use on /memory-engine, when starting, resuming or saving ongoing work, when they ask "where were we" or say something was already decided, or when research needs organizing into folders so it can be found again. Not for one-off questions.
argument-hint: "[project, or what to remember]"
allowed-tools: Bash(python -I "${CLAUDE_SKILL_DIR}/scripts/memory.py" *), Bash(python -I "${CLAUDE_SKILL_DIR}/scripts/taste.py" *), Bash(python3 -I "${CLAUDE_SKILL_DIR}/scripts/memory.py" *), Bash(python3 -I "${CLAUDE_SKILL_DIR}/scripts/taste.py" *)
hooks:
  Stop:
  - hooks:
    - type: command
      command: 'P=$(command -v python || command -v python3) || exit 0; "$P" -I "${CLAUDE_PLUGIN_ROOT}/skills/memory-engine/scripts/memory.py" close'
      timeout: 90
---

# Memory engine

The request: $ARGUMENTS

Each project is one folder. Every skill that works on it gets what it needs there and leaves what it learned there, so the person never says the same thing twice.

What the folder holds now comes with this page, as a note from a script. If no such note is here, run `open` first.

Every command is `python -I "${CLAUDE_SKILL_DIR}/scripts/memory.py"` and then:

| You need | Command or page |
|---|---|
| a fact, a decision, an answer | `look PROJECT words`; it prints the best saved answer whole |
| to start or resume work | `start PROJECT`: what always holds, what is next, where the rest is |
| to work on one aspect | `start PROJECT THREAD`: its own page and steps, and only the names of the others |
| a new project | `new "Name"`, never a folder made by hand |
| to log what they asked for | `request PROJECT "part" "what they want" "their words"`; the part is a skill or a section |
| to see what was met | `requests PROJECT [part]` |
| to settle one | `settle PROJECT ID done FILE "words in it that show it"`, or `not-met`, `dropped` or `open` with the reason. A rule for every time also needs what keeps it: `"script FILE"` or `"judgement: why"` |
| to sort a command | `sort PROJECT c1 "r5 r6"`, or `sort PROJECT c1 none "why"` |
| to do a step | `brief PROJECT STEP`; [do-a-step.md](references/do-a-step.md) |
| to show that a step is really done | the `proof` skill; its `proof.md` is the step's `evidence` |
| to test a finished step again | `recheck PROJECT STEP pass\|fail "what you saw"` |
| to keep an answer or an original | `topic PROJECT area/subject "what it covers"`; [keep-an-answer.md](references/keep-an-answer.md) |
| to change a fact, or sources disagree | [change-a-fact.md](references/change-a-fact.md) |
| to act on a mistake | [after-a-mistake.md](references/after-a-mistake.md) |
| what they like or reject in one kind of work | `python -I "${CLAUDE_SKILL_DIR}/scripts/taste.py" show KIND`, or `add KIND likes\|avoid "one line" --said "their words"`. Each kind has its own short page, which opens only for work of that kind. In a claude.ai project keep the same pages in its memory folder |
| the shape of a line | that file's section in [formats.md](references/formats.md) |

When `/essentials` is running, use its `project.py`; it takes the same commands.

**A question:** go straight to `look`, and open only the place it names. **Work:** run `start` first. If it names finished steps to test again, open the proof of one and `recheck` it; if it fails, fix that first. Say in a sentence or two where things stand, then do the next ready step. Never read a whole project or folder.

**One aspect at a time.** When a project has more than one aspect, such as the voices and the pictures of a film, each gets its own page in `threads/`, made with `thread PROJECT "Title" "what it covers"`. Start the one you work on, and the rest of the project stays closed. A new chat for it saves tokens only when this one is big: a note says when, and `handoff` says how.

**Corrections on finished work** are a new step, one for each round. Its `reads` name the skill page for that work, what the person likes and rejects, and their last corrections. Its `check` is their list, point by point. Then run `brief`.

## Keep every part small enough to open alone

- A folder says in one line what it is for, in its own `CONTEXT.md`.
- A file answers one question or does one job, and its name says which. Past about 1,500 tokens, split it.
- A fact has one home; everything else links to it. Move what is still true in files like `CONSULT.md` or `STATE.md` into the project's files.

## Save

When the person decides something, write it down in the same turn: the fact in `CONTEXT.md`, the finished step with its proof, one entry in `log.md`. A preference about how they like to work is a `[preference]` fact.

A script saves every instruction of theirs in the project's `commands.md`, in their words, the moment it comes in, and a check sends Claude back, twice at most, while one isn't sorted. Sort it into requests straight away, so nothing they said waits on your memory. Building it can come later.

**The whole picture is in the project's `now.md`:** what waits for them, what was decided, said and finished last. A script writes it at every save, so it costs nothing to keep. When they ask where things stand, read that page and link it; don't put it together again from the other files, and don't edit it. When they decide something in one chat, a script tells the project's other chats at their next message and before they finish.

Everything they want better, changed, redone or fixed, and every problem they mention, also in passing, gets its own `request` in that turn. A comment about a skill goes to the project for their skills. It is `done` only when a file shows it, and `check` looks again at every save. If they ask for the same thing again, log it again: it then counts as not met.

 Then tell them in plain words what was remembered. `close` checks the files before you may finish, but it can't see what was only said in the chat.

Save what is true, not a transcript. Leave out passwords, keys, card and ID numbers, and anything the person marks private.
