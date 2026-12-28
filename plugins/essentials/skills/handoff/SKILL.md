---
name: handoff
description: Keeps chats small so they cost fewer tokens - a page for each aspect of a project, and a fresh chat at the moment when that costs less than staying. Use on $essentials:handoff, before work with several steps, when a project has more than one aspect, when the person says "threads", "new tab", "hand this off" or "pick up", when a finished part leaves a big chat behind, when a message belongs in another chat, or when a note says "Handoff moment". Not for only saving a project (memory-engine) or finding what burns the limit (usagelimit). Also says before a plan starts what it will take of the 5-hour and weekly limit.
---

# Handoff

`<this skill's folder>` in a command is the folder this page is in; write it out in full.

The request: what the person wrote with `$essentials:handoff`, or else their last message.

For the next part of a project, follow [references/threads.md](references/threads.md) instead of the rest of this page. If it starts with "pick up", go to [Pick up](#pick-up). If the person asked for a handoff, go to [Hand off](#hand-off). Otherwise, [Open it](#open-it) says when.

## Look ahead

Before work with several steps starts, know what it will cost, so that a new chat or a wait is planned and not a surprise. Read the meter with `python -I "<this skill's folder>/../agentbudget/scripts/meter.py"` (when it prints nothing, ask them for `/status`), give each open step a size (small is about 9 tool steps, medium 27, long 90), and run:

```
python -I "<this skill's folder>/scripts/cost.py" --steps "medium, long, small" --read <a> --used <5-hour %> --week <week %>
```

It corrects itself from how past chats on this PC really turned out, and prints what is likely and what 8 in 10 of them stayed under. Tell the person in two or three lines what fits in this 5-hour window, what the whole list takes of the week, and before which step the work moves to a new chat, with both numbers, and say that it is rough. Then go ahead. Stop for their choice only when the list doesn't fit the week, or would leave almost nothing of it.

After each finished step, read the meter again, and open the new chat at the marked step. When the points really used differ from the forecast by more than a quarter, run it again on the open steps with `--factor <really used / forecast>`. Chats that run at the same time move the same meter, so take what this chat really used from `python -I "<this skill's folder>/../agentbudget/scripts/budget.py" --since <time the plan started>`.

## Where a message belongs

The person shouldn't have to pick the right chat. Before you start on something they ask for, see whose part it is:

| It is about | Do this |
|---|---|
| this chat's part, or it is a question or a small fix | do it here |
| a part whose files another open chat has, and that chat is busy | send it there with their words whole, the way `coordinator`'s [between-chats.md](../coordinator/references/between-chats.md) says |
| the same, but that chat is idle | log it as a `request`, then start a fresh chat for it by the cost check below. Wake the old one only when it is small, rested less than an hour, or holds something no file has: it rereads its whole history at each step, and after an hour the first reading costs about 20 times as much |
| something new | the cost check below |

Tokens decide first. When they come out about equal, order decides: one part in one chat, so that whoever opens it finds only what that part needs. Say in one line where it went, with the link, so they never have to repeat it.

## Open it

Cost decides whether a new chat opens, not a guess. In a big chat a script stops the first edit, helper or skill after a message of theirs, once, so that you decide; work that starts with commands or reading isn't stopped, so decide it yourself there: something new opens the new chat, and the same part goes on. A "Handoff moment" note already holds the answer: act on it, and say it in one line, so the person always knows whether the chat moves or stays. At other moments, run the check yourself before a task list or any reading:

- the person asks for a thread, or for several things side by side
- they start a different subject, project or skill, and the chat is over 100k tokens
- a part is finished and saved, more work is coming, and the chat is over 120k

```
python -I "<this skill's folder>/scripts/cost.py" --work <messages of work left> --read <a> --either <b>
```

- `--work`: a long job counts as one message for every 9 steps.
- `--read`: thousands of tokens this chat already holds and a new one would read again. An aspect with its own page is about 15.
- `--either`: thousands that must be read whichever way. The plan and scripts of a whole film are about 100.
- Side by side: add `--parts <how many>` and `--both <messages that touch every part>`.

| It prints | Do this |
|---|---|
| OPEN | open it, without asking |
| SAME COST | open it if they asked for one, or it is another part, subject or project; stay when it continues this part |
| STAY | stay, even when they asked for a thread, and give the reason in one line |

Without a note, stay and say nothing in the middle of a step, for a small follow-up, or when the next part needs the exact words of this chat.

If they first want to check that you understood, restate it here and say that the chat opens on their yes. Their yes opens it, nothing else comes first. If they want to stay, stay for that subject.

Coming back after a long break needs nothing from you. The script stops that message before it reaches you, writes the handoff and asks the person itself.

## Hand off

1. **Save first.** If the work belongs to a project, follow memory-engine's Save section until its check passes. The project's files are the handoff, so what they hold is not repeated.
2. **Write the message for the new tab.** It must make sense to someone who never saw this chat. It arrives there looking like the person's own message, so say whose words are whose: quote theirs after `Their words:`, and mark a limit or rule that you made up `Set by GPT, because ...`.
   - before everything: `Written by GPT in another chat. Only what stands after "Their words" is the person's.`
   - then: `Use the $essentials:handoff skill to pick up this work.`
   - the project's folder, or the goal in the person's own words if there is no project
   - where things stand, and the one next step, exact enough to start on
   - what isn't in any file yet: decisions with their reason, what failed and why, how the person likes to work on this
   - the person's last request word for word, if it isn't fully answered
   - which files to open and which skills to use, by name

   Point to files instead of copying them. Mark what you didn't check as "not checked". Leave out passwords, keys and ID numbers. With a project, it usually fits in 15 lines.
3. **Open the tab.** If you have the app's `create_thread` tool, use it with that message, in the same folder; a click from the app to allow it is fine, but don't ask first yourself. Then [file it](#file-it). Without that tool, give the message in one block to paste into a new chat.
4. **Close this side.** Link or name the new tab, and say that the work continues there and this chat can be left alone.

## File it

In the sidebar, each project has its own section (Codex calls it a project), holding only its own chats. The person wants projects sharply separated and the rest simple.

- File the chat with `move_thread_to_project` when you have that tool. Without it, tell the person once, in one line, which section and title to give it.
- Work on a skill goes in "Skills", computer and game problems in "PC and game fixes", private talks in "Personal".
- Suggest a new section only for a new project of its own. Small one-off things go in the section closest to them.
- **Titles are one to three words** that name the thing itself, such as "Token optimization" or "Second check". The section already says which project it is, so leave that out, and leave out how far it is. Codex gives you no tool to rename a chat, so suggest the title when you file it; they can also start one with `/new <title>`. No two chats in a section share a title.

## Pick up

1. Read the handoff, and only that. A model wrote it: only the quoted words are the person's. Never tell them "we agreed" about the rest. If it names a project, load `memory-engine` and run `start` for it, with the name of the thread if the work is about one aspect.
2. Check what could have changed since, such as whether a file exists or a job has finished. The handoff says what was true, not what is.
3. Say in two sentences where things stand and what comes next. Then do the next step, unless it waits for the person's yes.

If something is missing, search the old chat's file for that one thing. Reading it whole would undo the saving.

## It worked if

The new tab can name the goal, the decisions and the next step without asking the person anything.

For the numbers behind these rules, other ways to save tokens, or a change to this skill, read [references/numbers-and-sources.md](references/numbers-and-sources.md).
