# The whole picture: what is going on, and what is done twice

## The control room

One chat for each project that has several chats, pinned at the top of the sidebar and titled "Control room". The person comes there to hear the whole picture and to decide; the work happens in the other chats.

- **Brief them when they come.** Read the project's `now.md` and look with `ListAgents` which chats are busy. Say in a few lines what waits for them, what changed since their last visit, what clashes, and the one next step you recommend. If nothing changed, say that in one line.
- **Look who has it before you send work out.** If a chat is already changing that skill or file, don't order the same change again: say which chat has it, and log the wish there. Otherwise send it to the chat whose part it is, or open one, by `handoff`.
- **Write each decision down in the same turn,** as a `[decision]` in the project's `CONTEXT.md` with their words. A script tells the other chats at their next message and before they finish. What they decide in another chat counts as much; when two decisions clash, show both and ask which one holds.
- **One chat builds and uploads.** Name it, and let the others hand their changes to it.
- **It never runs by the clock.** A script renews `now.md` at every save for no tokens, so there is nothing to refresh between visits. Don't put it on a loop or wake chats to ask how far they are.
- **Keep it small.** No files are changed here except the project's memory. When a handoff note says OPEN, open a new control room, pin it, and unpin the old one.

`director` works here too once the person has typed `/director`; until then, take the next step from `now.md` yourself.

**Check:** after the briefing they can say what waits for them, which chat does what, and what comes next, without opening another chat.

## When to look for double work

Use it when several chats or parts have finished something, before a big new part starts, or when the person asks what is done double. It takes a page and a short command. Don't open chat histories for it, and don't wake a chat.

## Look

Read the project's `now.md`, run memory-engine's `requests` for the wishes, and use `ListAgents` for the open chats. Then give each chat one line: what it does, which files are its own, and what still has to be shown.

## Find what is double

| Done twice | Rework |
|---|---|
| Two chats have the same wish | one keeps it; the other gets a line in the project, not a message |
| A new script or test for something that exists | use what is there: `coordinator2`'s `history.py` reads chats back, `token-optimization`'s `measure.py` counts what they cost, `rsi` compares two versions, `proof` checks finished work |
| Several proofs that each wait for a run of their own | one real run that shows them all, with every check written down before it starts |
| Every small change gets its own build or upload | collect them; one chat builds once, after the last change |
| The same rule on two pages | one home, and a link from the other |

Two things that look alike but catch different faults both stay. Merge only when that saves more than the merging costs.

## Weigh cost against quality

The person wants very good, not perfect: the few steps that bring most of the quality (the Pareto rule), and tokens never saved at the cost of a good result. So do first what changes the result most. Stop when another round would cost more than it could still improve, and say what was left out. Three things are never cut: their words, the check that would catch a wrong result, and one real use of what they will use.

## Hand over

Write the outcome in the project's steps: every open wish has one owner and one next step. `director` takes its next step from there, and `consultant` looks further when the project as a whole is stuck. Show the person a short table with what was double and what became of it.

**Check:** no wish has two owners, and no two steps wait for a proof that one run could give.
