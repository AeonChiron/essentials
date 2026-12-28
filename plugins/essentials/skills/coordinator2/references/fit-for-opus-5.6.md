# Does this skill fit Opus 5.6 and Claude Code?

The person's skills run in Claude and in Codex. For GPT, hold the text against [When GPT runs it in Codex](#when-gpt-runs-it-in-codex) as well.

Hold a skill's text against this page, and every edit you write. It is `prompt-engineer`'s guide, `references/claude-code-skills.md` in that skill's folder (checked 2026-12-23), turned into things to look for. If that guide has a newer date, follow the guide and bring this page up to date.

A match is a finding only if changing it would change the result. A skill that works stays as it is.

## The writing

| Look for | Change it to |
|---|---|
| Something Claude already knows or does well | nothing; delete it. Keep this person's decisions, files, limits and taste |
| Steps spelled out where any good route works | the goal, the reason and the check. Keep exact steps only where a wrong move breaks something |
| "Think hard", "step by step", expert personas, or a request to write out its reasoning | nothing; thinking depth is the effort setting, and written-out reasoning can be refused |
| Capitals, "CRITICAL", the same reminder twice, forced summaries | the rule once, in a calm sentence |
| Grammar cut for brevity ("Drop conflicts. Keep five.") | full sentences that say what, when and how to tell |
| A ban | what to do instead, unless it is a real boundary with a reason |
| A strict word count, or the same count in several places | what the reply must hold, or one count in one place. It can run slightly over |
| Reasons about older models, or studies that explain a rule but don't change it | the rule alone |
| Sample texts copied from Anthropic's model guides | nothing; those are for apps that call the API |

## The work

| Look for | Change it to |
|---|---|
| Unclear stops, or "ask first" for small things | the few exact places to stop, and that everything else goes ahead. It can check in more than needed |
| Research with no depth or end | how deep to go, and when to stop. It can read more than the job needs |
| A full record, such as a contract review, with a length limit | leave nothing out, no length target. It writes short |
| Something new to look at | try the line "Make visuals look better."; it keeps visuals simple unless asked. Not for speed, behaviour or small changes |
| "Not generic", "high quality" | the exact patterns to avoid, by name |
| Slow tests or scripts run one after another | independent parts at the same time, quick checks first |
| No check at the end, or one that can't fail | one check that can fail |

## How Claude Code loads it

| Look for | Change it to |
|---|---|
| A description that starts with background | the main use and the person's own words first. Only the name and description are visible before use, and long lists get cut |
| A new skill where an old one could grow | an edit to the old one. Every extra skill has a cost |
| Long detail on the main page | a page in `references/`, one level deep, with a line saying when to open it. The main page is paid for on every turn |
| What matters most sits low on a long page | the top. After a long chat is summarized, about the first 5,000 tokens come back |
| "Now do this once" remarks | rules that hold for the whole task. The file isn't read again |
| Loose paths to its own files | `${CLAUDE_SKILL_DIR}`, forward slashes, quotes |
| It depends on a skill marked `disable-model-invocation: true` | another way. Claude can't call that one |
| `argument-hint` or `hooks` in a skill uploaded to claude.ai | leave them out; the upload rejects them |
| The wrong form | a rule for every session: CLAUDE.md. Something that must always happen: a hook. Exact repeatable steps: a script. A big reading job: `context: fork` or a helper |

## When GPT runs it in Codex

| Look for | Change it to |
|---|---|
| A tool only one of the apps has (buttons, opening or filing a chat, saving a plugin) | what has to happen, then the way for each app, and what to do without the tool |
| `${CLAUDE_SKILL_DIR}`, `$ARGUMENTS`, a line that starts with `!` | fine in the originals; `port.py` turns them into words |
| Prices, chat sizes, cache times | the numbers of the app that runs it |
| Broad rules about form that GPT follows by itself | nothing, one at a time, compared on the same task |
| A run nobody watches | how the result is verified, and to ask before handing over something else than was asked |

## How it is laid out (ICM)

- The main page is a map: what it's for, the rules that always hold, and which file to open for which job, down to the section.
- Each fact has one home. About another skill, say only when to use it.
- One job opens under about 8,000 tokens in all.
- Results don't live in the skill, and `memory-engine` keeps what a project remembers.
- A skill that fits on one short page stays one page.
- Links work: `python -I <memory-engine's folder>/scripts/icm/links.py <skill folder>`.

## Proof

Reading the text can show that a skill should fit. Only use can prove it: run the same three real requests with the old and the new version in fresh chats, and keep the new one only if it does better. If that wasn't done, say so.
