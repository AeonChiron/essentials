---
name: token-optimization
description: Gets the same work done for fewer tokens - fewer steps, smaller pictures, long output kept on disk - and never cuts the person's words, diffs or failures. Use on $essentials:token-optimization, before work with many commands, pictures, logs, big files or web pages, when they ask to work cheaply, when a "token saver" tool needs judging, or to see what a chat spent its tokens on. Not for a usage limit that runs out (usagelimit), a chat that got too big (handoff) or how many agents to use (agentbudget).
---

# Token optimization

`<this skill's folder>` in a command is the folder this page is in; write it out in full.

The request: what the person wrote with `$essentials:token-optimization`, or else their last message.

Work by this page for the rest of the chat. The aim is the same result for less, so a saving that weakens the result or its proof is a loss.

## The sum that decides

Every step sends the whole chat again. So one more step costs as much as reading this much text:

| Size of the chat | One more step costs as much as |
|---|---|
| 50k tokens | 7,500 characters |
| 100k | 11,800 |
| 200k | 20,500 |

- **Start with the simplest explanation.** Try the most direct check, read, or fix first before branching into multi-file searches or complex workarounds.
- **Save steps first.** Put everything that doesn't wait for an answer in one step: several calls together, commands joined in one line, a script written and run in the same command.
- **Shorten only what is longer than the table.** Below it, read the file or output whole. Above it, search or outline first, then read the full part you need at once, not slice by slice.
- **Wait without looking.** Run long jobs in the background instead of checking on them.

## Never cut

- the person's words, and what counts as done
- diffs, and a file you are about to change
- errors, failing tests, stack traces and exit codes
- the output that proves a check
- instructions you have to follow, such as a skill's page

If a shortened output could be hiding the answer, open the full copy.

## What comes in

- **Installs, builds, test runs, downloads, conversions:** run them through the filter. It keeps the full output on disk, shows every failure it has room for, says what it left out, and passes on the exit code.
  ```
  python -I "<this skill's folder>/scripts/quiet.py" "cd app && npm test"
  ```
- **Your own scripts:** print the answer, such as counts and the rows that matter, and save the rest to a file.
- **Web pages, API replies, data:** save them, then print only what the question needs.
- **Pictures** cost by squares of 32 × 32 pixels: a 1920×1080 frame is about 2,040 of them, at 960×540 it is 510 (some models count a square as a little more than one token). To find or compare, use small copies or several on one sheet. To judge faces, hands, text or a finished shot, use full size, or a crop of that spot. Write down what you saw, because a summary of a long chat doesn't keep the pictures.

Codex cuts long output in the middle and keeps no copy for you, so send anything long through the filter above.

## What goes out

Writing costs five times as much as reading. Change a file with an edit instead of writing it again, and give a script you will run again its own file and arguments.

## Measure

Codex doesn't tell a script what each step weighed. `/status` and the usage page show the person the totals, and `handoff`'s `cost.py` finds the size of this chat. Start with what must be biggest by the table above, and tell the person when it belongs to a neighbour: `handoff` for the size of a chat, `usagelimit` for models, effort and connectors.

Judge a change or a tool by the weight of a message and by whether the checks still pass, on the same kind of work before and after. Never by the tool's own counter: it doesn't see extra steps. If more checks fail, undo the change.

**A token-saving tool to judge?** Read [evidence.md](references/evidence.md) first. Installing one needs the person's yes.
