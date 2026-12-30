# Writing for GPT

For a prompt, rule or skill that a GPT model will read, such as `AGENTS.md` or a Codex skill. Taken 2026-12-30 from OpenAI's [guide for GPT-5.6](https://developers.openai.com/api/docs/guides/prompt-guidance-gpt-5p6.md). For a newer model, open its own guide first and bring this page up to date.

- **The form:** short sections, only the ones it needs: role, goal, success criteria, constraints, tools, output, stop rules.
- **The destination, not every step.** Say what a good result holds and when to stop.
- **No two rules that disagree.** It follows the text closely, so search the whole file for a clash before adding a line.
- **"Always", "never" and "must" only for what is always true.** For a judgement, give the rule for deciding.
- **Say what it may do by itself** and what needs a yes: writing outside, deleting, buying, a bigger job. Say it once. Repeating "ask first" makes it stop when it shouldn't.
- **Length:** it writes shorter than GPT-5.5, so try without "be concise". When you do want it shorter, name what must stay in.
- **Tone:** name the writing choices. "Friendly" alone says little.
- **The check:** name the test to run after a change, and what to say when it can't be run.
- **Changing an older prompt:** first run it as it is, then take out one group of lines at a time and run the same requests again.

**Check:** run the same real request with the old and the new text on that model. If that can't be done here, say that it wasn't tried.
