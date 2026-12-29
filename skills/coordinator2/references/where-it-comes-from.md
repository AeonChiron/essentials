# Where this skill comes from

Read before changing coordinator2. Built 2026-12-23. The code below was read at these exact versions; none of it was run or copied in.

| Project | Version read | What was taken |
|---|---|---|
| [TerenceBristol/claude-improve](https://github.com/TerenceBristol/claude-improve) (MIT), the best match | `886125d`, 2026-12-02 | remove before adding; a repeated rule is a rule that isn't working, so don't write it again; never re-suggest a refused change; exact text written down before the yes; how to find messages typed while Claude was working |
| [microsoft/SkillOpt](https://github.com/microsoft/SkillOpt) (MIT) | `5abfe0b`, 2026-12-23 | few small edits; nothing live changes before approval; back up first. Its automatic replay and scoring was left out: it re-runs tasks at a cost and needs work that can be scored |
| [netresearch/retro-skill](https://github.com/netresearch/retro-skill) (MIT and CC-BY-SA) | `57cac1d`, 2026-12-23 | judge whether a skill was too heavy for the job; a rule that existed doesn't close a problem that happened anyway |
| [giannimassi/agent-retro](https://github.com/giannimassi/agent-retro) (MIT) | `b09bc15`, 2026-04-29 | read the chat file, not the memory of it. Its reader doesn't separate subagent reports from the person's words |
| [glebis/claude-skills](https://github.com/glebis/claude-skills) retrospective (MIT) | `6445d58`, 2026-12-09 | one question at the end that approves by number |
| [BayramAnnakov/claude-reflect](https://github.com/BayramAnnakov/claude-reflect) (MIT) | `b6c4232`, 2026-10-02 | let Claude judge what a correction is, instead of matching words like "no" or "actually" |

The person's own skills it builds on: `coordinator` (its Learn section) and `skill-evolve` (the format of the ledger, now explained in the ledger itself).

## Why it is shaped this way

- **A script reads the chats.** On this PC, 136 of 687 typed messages had been sent while Claude was working. Those are stored differently, and a plain search misses them. Subagent reports are stored as if the person had typed them.
- **The ledger has a fixed path.** Claude Code keeps memory files per project folder, so a ledger kept there can't be seen from the next project. On the day this was built, skill-evolve had not loaded in any of the 25 chats on this PC, and no ledger existed.
- **It runs when called, not on a schedule.** Lessons come from friction, not from the calendar.
- **The chat shows a plain table, and the exact wording waits in a file.** The first review, on 2026-12-23, put old and new text for five changes in the chat, and the person asked for it to be "way clearer".
- **It carries the Opus 5.6 rules itself.** On 2026-12-23 the person asked for all of `prompt-engineer`'s specifics on 5.6 to be in here too. They were turned into a review checklist, and the guide stays the source when the two differ.
- **prompt-engineer's guide opens by itself.** "Load prompt-engineer first" was a sentence in step 3, and the person still had to ask for it again on 2026-12-23. A saved rule that is needed twice needs another approach, so the guide is now part of the page.
- **Lessons have three layers, on a page of their own.** Ordered by the person on 2026-12-24, with "state the solution you found", not only the mistake. skill-evolve sorts into two (general or project), so its Triage and Edit sections are no longer loaded here: two ways to sort would contradict each other. Its strip test lives on in `three-layers.md`.
- **It no longer leans on skill-evolve.** On 2026-12-24 the person asked if the two are the same. In 42 chats over 30 days skill-evolve loaded twice, both times because this skill called it, and never when the person corrected something. The chats keep every correction, so nothing has to be caught on the spot. What only it had, watching for stated rules, moved here.
- **A solution is tried on the old mistake.** In the first review done this way, a film shot the person called stiff and later choppy had passed a check for repeated pictures. Measuring how much it moves showed at once that the movement died away.

- **Corrections go in on the spot.** Ordered by the person on 2026-12-29: "constantly updating all skills when I have corrections, instantly". It replaces their choice of 2026-12-26 to wait for the end of the project. Because a skill rarely opened itself at a correction, the script that runs with each message (`user_prompt.py`) names this one.

## The shared cause, added 2026-12-26

The person asked that a review looks for one overarching cause before it treats every problem as different. The way to do it comes from [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan, 3f7f415, MIT: `correct` groups mistakes into classes and counts a class once it has happened twice, `interrogate` merges findings that share a root cause, and `principle-fix-root-causes` fixes the first place that went wrong, not where it showed. The test on each problem is our own: it keeps a nice story from swallowing problems that really are separate.
