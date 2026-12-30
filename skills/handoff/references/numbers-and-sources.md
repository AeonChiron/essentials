# Numbers and sources

Checked 2026-12-23. Prices, cache times and limits change, so check them again before relying on them.

## Why the limits are where they are

Measured on the person's own 30 chats, 3 to 23 December 2026, from token counts only. Weighted with public API prices for Opus 5.6, because Anthropic doesn't publish exactly how plan limits are counted.

- Rereading was 97.5% of raw tokens and about 43% of weighted usage. Cached rereads cost a twentieth of new text.
- A fresh tab starts at about 85k tokens (tools, connectors, skills). After an automatic summary, a chat still held about 149k.
- A new tab costs about as much as 17 steps of work in a 300k chat, 31 in a 200k chat and 61 in a 150k chat. A step is one call to the model; one message from the person took 9 on average.
- Replaying those chats with a switch at 200k to 250k saved 3 to 8%. Switching at 150k with a heavy handoff lost about 2%.
- The cache of a main chat lasts one hour on a subscription. After that, the next message processes the whole chat again: at 300k, about five times what a new tab costs. Those reloads were 7% of all usage.

The break limit in the script is 150k, because below that the saving is too small to interrupt anyone.

## When a thread pays, measured on 2026-12-24

The person's 17 biggest chats were replayed call by call, with the same new text, answers and pauses, in Opus 5.6 prices. The replay came within 4% of the film chat's real cost and 3% of all of them. Its scripts are in `~/.claude/skill-reviews/2026-12-24-threads-cost/`.

| Way of working | Cost against one long chat |
|---|---|
| The film, a chat for each aspect from the start | 14 to 17% more |
| The film, a new chat between parts, only over 250k | 6% less |
| All 17, a new chat between parts, only over 250k | 8% less |
| The same, plus a new chat after a break of an hour | 11% less; the worst single chat cost 1% more |

- **Why always splitting loses:** half of the film's calls answered notes that touched several aspects, so each chat had to look at the same cut again. Chats left waiting also lost their cache: 12 full reloads instead of 2.
- **Why a big chat is the moment:** at about 365k the app summarizes, and that costs about 109k new tokens. A fresh chat costs about 48k plus what it reads.
- **What one new chat costs against staying,** from `scripts/cost.py`, when it reads 15k again (60k in brackets). Corrected on 2026-12-25: the older list here let the new chat grow without ever being summarized.

| This chat | 1 message left | 3 left | 5 left | 12 left |
|---|---|---|---|---|
| 100k | +93% | +29% | +16% | +6% |
| 200k | +60% | +6% (+28%) | -9% (+8%) | -3% (+5%) |
| 300k | +38% | -19% (-3%) | -15% (+1%) | -6% (+2%) |

- **What it reads again decides it.** Timing 2, opened on 2026-12-25, read about 130k before it started. Most of that had to be read either way, so its own chat came out at +2%: the same.
- **Three chats side by side** from a 200k chat: 3 to 14% less when the parts share nothing, 1 to 11% more when half the messages touch every part.
- **Estimated, not known:** where parts ended in the other 16 chats (one message in three, drawn ten times), and 15k tokens to get going in a new chat. At 40k, the 11% became 6%.

## The best moment for each chat, 2026-12-30

`cost.py` compares staying with a new chat for an ordinary next part (3, 6 and 12 messages, reading 15k or 40k again). The smallest size at which the new chat is more than 5% cheaper, by what a chat starts with and how much each step adds:

| Starts with | 2k a step | 4k a step | 6k a step |
|---|---|---|---|
| 50k | 150k | 170k | 180k |
| 70k | 200k | 220k | 210k |
| 87k, a thread in a claude.ai project | 240k | 240k | 260k |
| 105k | 280k | 280k | never |
| 130k | never | never | never |

"Never" means that the app's own summary comes first and is cheaper. The differences between neighbours are inside the error of the estimate. So the cheapest thing anyone can do is start with less: fewer connectors make every later chat cheaper and move the moment forward. In a claude.ai project the size is added up from the text of messages, calls and results, because no record is kept there, so it is rougher.

## Other ways to save tokens without losing quality

1. Turn off connectors a chat doesn't need. Their descriptions were about 28k tokens on every step, up to 5% of usage.
2. Fewer rounds. On the film, 83% of the usage came after the first full cut, 52% on corrections from cut 3 to 14. So approve one sample before making the rest of a set, gather all notes on a version into one message, and plan the whole round before changing anything.
3. Send a big reading job to a helper that returns a summary. The helper uses tokens too, so it pays off only when the reading is large.
4. Keep long logs out of the chat: filter them first. They added 15 to 64% over six turns in an outside test of two runs.
5. Choose the model at the start. Switching makes the new model process the whole chat again. Changing effort on Opus 5.6 doesn't.
6. Stay in the same tab for small related fixes in a row.

`usagelimit` finds what is burning the limit on this PC.

## Where it comes from

Code read at these versions; none was copied in or installed.

| Project | Version | What was taken |
|---|---|---|
| [obie/auto-handoff](https://github.com/obie/auto-handoff) (MIT) | `b69214c` | the outline (decisions with reasons, dead ends, next step first), and that a cold chat is the wrong moment to ask the model for a handoff |
| [alexknowshtml/claude-auto-handoff](https://github.com/alexknowshtml/claude-auto-handoff) (MIT) | `e052b22` | facts taken from the record by code, the last request word for word, and "a starting point, not a fact" |
| [mattpocock/skills](https://github.com/mattpocock/skills) (MIT) | `688f28b` | point to files instead of copying, name the skills to use, decide only between parts |
| [inevolin/claude-code-usage-analysis](https://github.com/inevolin/claude-code-usage-analysis) (MIT) | README, 2026-11-23 | the outside measurements |
| [gsd-build/get-shit-done](https://github.com/gsd-build/get-shit-done) (MIT), for threads | `bdcaab2` | one folder with shared pages and a page for each stream of work, and that each chat must name its own stream: one shared "active" marker let chats switch each other's work |
| Claude Code docs: [costs](https://code.claude.com/docs/en/costs), [prompt caching](https://code.claude.com/docs/en/prompt-caching), [hooks](https://code.claude.com/docs/en/hooks) | 2026-12-23 | cache times, what reloads a chat, how a hook can stop a message |

The first two clear or run by themselves. Here a new chat opens by itself only when `cost.py` says it saves tokens, as the person asked on 2026-12-24 and 25. After a long break the message is stopped once, so they choose.
