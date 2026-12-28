# Writing skills for Claude Code and Opus 5.6

For writing or changing a skill, agent, hook or CLAUDE.md. Checked 2026-12-23 against the sources below, and 2026-12-26 against the first two. Reopen them when the model or Claude Code has moved on, because the facts here change.

## Choose the right form first

| Need | Use |
|---|---|
| A way of working, brought in when relevant | a skill |
| A short fact or rule needed in every session | CLAUDE.md, kept very short |
| Something that must happen every time, without judgment | a hook |
| Exact, repeatable steps | a script the skill runs |
| A big read-heavy side job | a skill with `context: fork`, or a subagent |

## How Claude Code treats a skill

- Only the name and description are visible until it is used. The description decides whether it triggers, so put the main use and the person's own words first.
- With many skills installed, Claude Code drops descriptions to fit, starting with the least used. One more skill has a cost. Improve an existing one before adding another.
- Once used, the whole SKILL.md stays in the conversation and costs tokens on every turn. Long detail goes in `references/`, one level deep, with a line saying when to open it.
- The file isn't read again later. Write rules that hold for the whole task ("after every edit"), not one-time remarks.
- After a long conversation is summarized, only about the first 5,000 tokens of each skill return, and the oldest skills may be dropped. Put what matters most at the top.
- Refer to the skill's own files with `${CLAUDE_SKILL_DIR}`, forward slashes and quotes.
- `disable-model-invocation: true` is for skills only the person should start. Claude can't call those, so no other skill may depend on calling one.
- Fields such as `argument-hint` and `hooks` are only for Claude Code. An upload to claude.ai rejects them.

## Lay it out the ICM way

[ICM](https://github.com/RinDig/icm-architect) is the structure the person chose for everything they build. Set it up while writing the skill; the finished skill never needs to mention it.

- **The main page is a map:** what the skill is for, the rules that always hold, and which file to open for which job, down to the section.
- **One home per fact.** Say it once and link to it. About another skill, say only when to use it.
- **Ask of every part: which other skills would this help?** If several, it lives in the skill whose job it is, and each of the others gets one line saying when to open it. If it holds whichever skill is running, it is one line in `CLAUDE.md`.
- **One job stays under about 8,000 tokens,** counting the main page and everything it opens for that job.
- **Results don't live in the skill.** Its files stay the same from run to run; what a run makes goes to the person.
- **Leave memory out.** `memory-engine` handles how every skill gets, saves and updates a project's information.
- **End on a check that can fail.**
- **Don't split what is small.** A skill that fits on one short page stays one page.

To test the links, run `python -I <memory-engine's folder>/scripts/icm/links.py <skill folder>`.

## How Opus 5.6 changes the writing

- It already knows a lot. Keep only what it couldn't know: this person's decisions, files, limits and taste. Test each line: would the result change without it?
- Give the goal, the reason and the check. Fix the exact steps only where a wrong move breaks something.
- Leave depth of thinking to the effort setting. Drop "think hard" and any request to write out reasoning.
- Drop rules made for older models: shouting, repeated reminders, forced summaries, grammar-cutting for brevity.
- Say exactly where to stop for the person, and that everything else goes ahead.
- For a design skill, name the exact patterns to avoid. "Not generic" only swaps one default for another.
- Don't paste in the sample texts from Anthropic's model guides. They are for apps that call the API.

## Lines that make Claude worse

Current models follow instructions closely and literally, so a line written for an older model can do harm. Look for these in what you write and in what is already there.

| The line | What it causes | Write instead |
|---|---|---|
| "Try to", "if possible", on something required | it is read as permission to skip it | the plain instruction |
| "Be extra careful", "mistakes are costly" | more thinking and more unfinished answers, with no risk named | the risky action and its reason: "Deleting can't be undone; confirm the names first" |
| "Be thorough", "double-check your work" | extra turns and cost; it already checks its work | the one check that matters, and the failure it catches |
| "Ask before any change" | it stops on routine work | the exact actions that need a yes, each with its reason. If one must never run without a yes, enforce it with a hook or a permission rule too |
| Two rules that disagree, in one file or across files that load together | it often follows the more cautious one, even when that isn't the one meant | one rule. If it isn't clear which is current, ask the person |
| "Be brief" or "use simple words", with no scope | it spreads into documents and product text for other readers | who it is for: "in your replies to me" |
| "Always use subagents" | the cost multiplies, often for the same result | when splitting pays: large, independent pieces |
| "Don't narrate", "save everything for the end" | long silences | when an update is wanted |
| A time or token limit that nothing enforces | work cut short to fit it | the real limit, or nothing |
| One perfect example | its length, tone and structure get copied | several different ones, marked as examples; a single one only to fix an exact format |
| A new exception for every past mistake | a maze that fails between the cases | the principle behind them, and a way to check the work |
| "No longer", "now works differently" | it hints at an old version Claude never saw | the current rule, as if it had always been so |
| A description that gains a phrase after every missed trigger | it costs tokens in every chat and covers new wording badly | the kinds of request it is for |

## What to keep when you clean up

The aim is a better fit, not a shorter page. Change a line only when you can name the harm it does, and if nothing does harm, change nothing.

- **Context:** who it is for, facts about their setup, their quality bar, and the reasons behind rules. Only the person knows these. Too little context gives generic work.
- **Exact steps for fragile work,** such as deleting, signing in or moving files.
- **Bans on a mistake that still happens,** and safety and approval checks.
- **What Claude must try before it says it can't,** such as "run it and read the error first".
- **Detail in tool descriptions:** what a tool does, when to use it and when not, what each input means, and what it doesn't return. These are usually too short, not too long.

## Prove it

1. Try three real requests without the skill, and note what goes wrong.
2. Write the least that fixes it.
3. Run the same requests in a fresh session with the skill. If the result isn't better, cut or drop it.
4. Check that it triggers when it should and stays quiet when it shouldn't.

Test one change at a time, on the same model and effort, with at least one hard request, because easy ones pass either way. Run the old version more than once: a difference smaller than its own ups and downs proves nothing. Judge by what Claude does, not by asking it whether it needs the rule. If a cut made things worse, put the rule back in its shortest form. Check the page again when a new model comes out.

## When GPT runs it in Codex

The person's originals run in both apps, so the text above still counts. For Codex, know this too (checked 2026-12-27):

- Codex shows only the names of skills until one is opened. The pack's start-up note adds the descriptions, so the main use still goes first there. A description may hold 1,024 characters.
- It reads only `name` and `description` at the top of a page. Who may start a skill goes in `agents/openai.yaml` (`allow_implicit_invocation: false`), and hooks go in the plugin.
- `${CLAUDE_SKILL_DIR}`, `$ARGUMENTS` and lines that start with `!` do nothing. `port.py` turns them into plain words, and stops when it meets something new.
- A rule for every session goes in `~/.codex/AGENTS.md`. All such files together are cut off at 32 KB.
- GPT starts helpers only when the person, `AGENTS.md` or a skill asks for them, so a skill that needs one has to say so.
- With GPT-6.3, start from the text that exists, take out broad rules about form one at a time, and compare on the same tasks. Leave it room to disagree with evidence, and say how a result is verified.

Sources: OpenAI's [skills](https://learn.chatgpt.com/docs/build-skills), [hooks](https://learn.chatgpt.com/docs/hooks), [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and [GPT-6.3 guide](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) · Anthropic's [prompt audit](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/prompt-audit.md) and [model migration](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/model-migration.md) pages, read at `719bc4d`, 2026-12-22 · [Claude Code skills](https://code.claude.com/docs/en/skills) · [Skill writing guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) · [Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6) · [Opus 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5)
