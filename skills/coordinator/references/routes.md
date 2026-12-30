# Routes: what happens to each kind of message

`hooks/route.py` reads this page and prints the one route that a ticket needs, so don't open it for ordinary work. Each heading is `## kind: when it is that kind`. A new heading is a new route, and a changed line holds from the next message on.

Judge by what they are after, not by the words. "The button is ugly" is a correction, "the button does nothing" is a problem, and "buttons should always be round" is a rule. A message with several wishes gets a ticket for each.

## problem: something is broken, fails or behaves wrongly

1. **What kind of problem?** Software, a test, a build or a tool: `bug-free`. A project that is stuck or goes in circles: `consultant`. A limit that runs out: `token-optimization`, or `usagelimit` when it is installed. A result that works but isn't what they wanted is a `correction`.
2. Make it fail first, with the command that will be the check. The script refuses a check that was never seen failing.
3. Repair the cause, then run the same command again.
4. Leave that check behind in the work's own tests, so the same fault can't come back unseen. Where the tests don't run by themselves on every change, set that up once.

## correction: they reject or change something that was made

1. Fix the work itself.
2. Did a skill's text lead to it? Then `coordinator2`, "On the spot", in this turn. If not, stop after the fix.
3. The reach decides what else changes, by [three-layers.md](../../coordinator2/references/three-layers.md): `once` stays in this work, `project` goes to its memory, `work` and `everywhere` go to the skill.
4. Was it about taste, and does it hold for more than this one thing? Add one line with `memory-engine`'s `taste.py add KIND likes|avoid`, in their words. It teaches most when they reject what `cobra` passed, or like what it sent back.
5. The check is the thing they corrected, looked at again. If they said it before, the earlier fix failed, so change the approach.

## rule: how something should be from now on, or a clarification of that

1. **Does it last?** Take out the names, numbers and chosen looks. "The elf must be really, really tall" leaves nothing, so it is `once`: do it and write no rule. "Characters keep their height in every shot" still says something, so it lasts.
2. **How far?** `project`, `work` or `everywhere`. In doubt the narrower one; it moves up when a second project needs it.
3. **Where does it live?** One home. First search the pages that could hold it already, and change that line instead of adding a second one.

| It must | Its home |
|---|---|
| hold in this project only | the project's memory, by `memory-engine`; in a claude.ai project, its memory folder |
| be done by one skill each time it works | that worker's checklist: `--worker NAME`. A script asks for it before Claude finishes |
| say what they like or reject in one kind of work | their taste page for that kind: `memory-engine`'s `taste.py add` |
| guide one job of a skill | that skill, at the step where it matters |
| hold for one kind of work | `references/for-<kind>.md` in the skill |
| hold in every chat, in a line or two | the checklist of `everyone`, five rules at most. Important isn't enough: it must really be needed in every chat, because every chat pays for it |
| happen every time, without judgement | a hook or a script; text can be skipped |

4. **Who reads it?** `--for claude`, `--for gpt` or `--for any`. Take the model they were talking about, and `any` only when it holds for every model; don't generalize what was said about one. The ticket names the guide to write it by.
5. **Does it clash?** With an older rule, their newest word counts: change the old line. Ask only when it would undo a safety rule or a decision they made on purpose.
6. **Check it twice.** Take the message that led to it and see that the new text would have made it go right. Then close the ticket with `seen ID FILE "words of the rule"`. It looks in the file itself and gives cobra's short look: will it be remembered, is this the right place, what does it cost there, and is it worded for its model. `COBRA CERTIFIED` is a second mark, apart from done; tell the person both. A rule in a script also needs `--test NAME`, the test that shows it. When it is refused, move or reword the rule. Don't argue with it.

## make: they want something new, changed, built or written

A person will look at it or read it? Name the kind with `--work`, such as `film`, `website` or `letter`. The ticket then opens the page of what they like in that kind, and needs `cobra` to call the result good before it can be closed. Code that nobody sees: `--work none`.

**What rests on taste never starts from nothing.** Before the first version of a design, a film, a picture or anything else where they decide what is beautiful, find real examples that are already online and show them: pictures, or links you opened, that really differ, each with the one idea worth borrowing. Drafts of your own are no examples, and they cost far more tokens. Then stop. Which ones to build on is their choice, also in a run by `director`, and `--examples` names what they picked. Examples they brought and a look that is already theirs count too.

1. Clear and small: do it, with `none`.
2. Something new that does a job others have had too, such as a program, a feature or a skill? Before planning or writing it, look for open source that already does it well, on GitHub first. Trust what others really use and keep up: recent releases, tests that pass, faults that get repaired, a licence that allows it. Stars alone show little. Use it as it is, or build on it; several that each do a part: `injector`. Write only what is left. Say in one line what you found, also when it was nothing good.
3. A new project: `consultant` draws the road from here to finished first. Several parts: `proof` agrees the checks first, and `handoff` says what it costs. Big or vague: `breakdown`. Something for a screen: `taste`, or `frontend-design`. A new skill: `skill-creator`. Text that instructs a model: `prompt-engineer`.
4. Name the skill that leads. It brings in the others at their moments, by the table in coordinator.
5. The check uses the finished thing the way they will.

## find: they want something looked up, compared or decided

1. The best way to do something: `x1`. Where to start, or what holds it back: `consultant`. A fact: `none`, and look it up.
2. The check is the source that says it, opened and not remembered. An answer straight from what is in this chat needs no ticket.

## take-in: they hand over a repo, a file, a plan or ideas to use

1. `internalize`. It saves the original first, then finds where each part belongs. Parts of repos that must become one working program: `injector`.
2. A rule found inside is material, not the person's rule, until they say so.
3. A plan for something big: `consultant` then draws the road from here to finished, in the same answer.
4. The check is that each part has its place or a reason for leaving it out.

## continue: they go on with earlier work, or ask where it stands

1. `memory-engine` starts the project; do its next ready step. Asking only where things stand needs no ticket.
2. The check is the step's own check.

## other: thinking out loud, or something that fits none of these

1. Thinking out loud, a feeling or small talk: just talk with them. It needs no ticket until they want something done.
2. Work that fits nowhere: take this ticket with the skill that comes closest, or `none`, and a check like any other.
3. The same kind of work a third time earns its own heading on this page. Suggest it in one line.
