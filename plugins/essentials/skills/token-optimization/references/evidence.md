# Why the rules are what they are

Checked 2026-12-26. Open this to judge a token-saving tool or to change this skill.

## Where the person's tokens went

`measure.py --days 30` on 2026-12-26: 50 chats, 646 messages, 8,076 steps, average chat size 232k tokens. Compare with this line later: **a message weighs 146, takes 13 steps, and 45% of steps use one tool.**

| Share of the weight | What |
|---|---|
| 38% | rereading the chat: steps × size |
| 23% | new text |
| 21% | writing and thinking |
| 17% | rebuilding the chat: after a summary 8%, after a long break 5%, starting one 3% |

Inside that: pictures 7.9%, commands and scripts Claude wrote 6.8%, output of its own scripts 3.3%, files read about 3.7%. All output of git, tests, builds and file listings together: 0.5%.

## The sum behind the table

In Codex the table on the main page is the same sum with OpenAI's rates, where storing costs nothing extra: a step costs size × 0.05 + 1,800, and output 2.07 a token. Everything below was measured in Claude.

In Opus 5.6 prices, against one new token: reread 0.05, stored for an hour 2, written 5. A step rereads the chat and adds about 300 written tokens: size × 0.05 + 2,100. Output cost 3.07 a token on average, counting the rereads that followed. Divide the two, times 3.6 characters. With few steps left, output costs less than 3.07, so the table is on the careful side.

## The plan this came from

Another model's plan proposed RTK, Headroom and a skill. What the check changed:

| It said | What was found | Here |
|---|---|---|
| RTK is the highest return of all | It touches 0.5% of this person's weight. [JetBrains](https://blog.jetbrains.com/ai/2026/07/rtk-claude-code-token-savings/), 425 paid runs: 7.6% dearer at low effort, no difference at high, while its counter reported 96 million tokens saved | left out; `quiet.py` does the useful part |
| Headroom's CacheAligner protects the cache | It only warns, never changes anything, and is off by default because "gains are marginal in practice" (`headroom/config.py`, line 82). Lost cache without a known reason was 0.2% here | left out |
| Reversible storage needs Headroom | Claude Code saves output over 30,000 characters by itself | the full copy of `quiet.py` |
| Move anything over 10 KB out of the chat | At this person's sizes the point is about 15,000 characters, and most long outputs were pages that had to be read | the table |
| Never open a file over 300 lines without its outline | 300 lines are about 12,000 characters, so the extra step costs more than it saves | the table |
| Save scripts instead of writing them again | Only 21 of 1,192 long commands were mostly a repeat | one line |
| Leave user words, diffs, failures and proof alone | Right. RTK cuts a diff at 500 lines and 100 lines a block unless told not to | Never cut |
| Judge cost and correctness together | Right | Measure |

What the plan missed: steps, pictures, and that Claude Code already does part of it.

## When a summary comes

By the numbers in `handoff`, a step costs least when the app summarizes at about 365k tokens, which is what it does now: 18.2k a step, against 21.3k at 250k and 18.9k at 450k. Leave that setting alone.

## Not known

- Whether this page changes how Claude works enough to matter. That takes a week of normal work and the comparison above.
- Weights use public API prices. How plan limits are counted isn't published.

Prices: [pricing](https://platform.claude.com/docs/en/about-claude/pricing). Pictures: [vision](https://platform.claude.com/docs/en/build-with-claude/vision). Long output: [tools reference](https://code.claude.com/docs/en/tools-reference). The cards on each repo are in the project `my-system`, `library/agent-tools/token-savers/`.
