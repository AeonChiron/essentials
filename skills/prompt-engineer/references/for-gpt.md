# Writing for GPT and Codex

For a prompt, rule or skill that a GPT model will read, such as `AGENTS.md` or a Codex skill. Checked 2026-12-30 against OpenAI's pages below, when GPT-6.3 Astra was the newest model. For a newer one, open its page first and bring this one up to date.

## The writing

From the page for GPT-6.3 Astra:

- **Changing an older prompt:** start from it as it is. Take out broad lines about formatting, coding style or design one at a time, keep the output formats something depends on, and compare on the same requests with the same reasoning setting.
- **Work nobody watches:** say how the result is verified, that it asks before it delivers something else than was asked, and that a blocker on one part doesn't stop the rest.
- **When the person disagrees,** it should weigh what they say: hold its ground with reasons, look it up when unsure, and name its mistake when it was wrong.
- **Progress:** say how often to report and what.
- **Text for others:** name the audience and the purpose, and keep internal notes out.

From the guide for GPT-5.6, which the newer page doesn't take back:

- **The form:** short sections, only the ones it needs: role, goal, success criteria, constraints, tools, output, stop rules.
- **The destination, not every step.** Say what a good result holds and when to stop.
- **No two rules that disagree.** Search the whole file for a clash before adding a line.
- **"Always", "never" and "must" only for what is always true.** For a judgement, give the rule for deciding.
- **Say once what it may do by itself** and what needs a yes: writing outside, deleting, buying, a bigger job.
- **Tone:** name the writing choices. "Friendly" alone says little.
- **The check:** name the test to run after a change, and what to say when it can't be run.

## The same thing in both apps

| Need | Claude Code | Codex |
|---|---|---|
| Rules for every chat | `CLAUDE.md` | `AGENTS.md`; the one closest to the file wins |
| A skill | `SKILL.md` in `.claude/skills/<name>/` | `SKILL.md` in `.agents/skills/<name>/` |
| What makes it open | its description | its **name**: newer versions of the command line leave descriptions out at first, so the name has to say the job |
| Only the person may start it | `disable-model-invocation: true` in the header | `allow_implicit_invocation: false` in `agents/openai.yaml` |
| Calling it by name | `/name` | `$name` |
| A helper with its own job | `.claude/agents/<name>.md` | `.codex/agents/<name>.toml`, with `developer_instructions`; starts only when the person or a page asks for it |
| Something that must happen every time | a hook in `settings.json` or a plugin | a hook in `.codex/hooks.json` or a plugin; the person has to trust it first, and again after each change |

In a skill's header, both apps know `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools`.

**Only in Claude Code,** so leave it out of a page for GPT: `context: fork`, `argument-hint`, `$ARGUMENTS`, `${CLAUDE_SKILL_DIR}`, commands that run while the page loads, and `AskUserQuestion`. Write what it is for in plain words: "ask the person", "the script beside this page".

**Check:** run the same real request with the old and the new text on that model. If that can't be done here, say that it wasn't tried.

## Sources

[GPT-6.3 Astra](https://developers.openai.com/api/docs/guides/latest-model) · [GPT-5.6](https://developers.openai.com/api/docs/guides/prompt-guidance-gpt-5p6.md) · Codex: [skills](https://learn.chatgpt.com/docs/build-skills), [AGENTS.md and the rest](https://learn.chatgpt.com/docs/customization/overview), [helpers](https://learn.chatgpt.com/docs/agent-configuration/subagents), [hooks](https://learn.chatgpt.com/docs/hooks) · [Claude Code skills](https://code.claude.com/docs/en/skills)
