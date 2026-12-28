# Where the numbers come from

Checked 24 December 2026; forecasts replayed and prices rechecked 27 December 2026. Recheck when a new model comes out or prices change; prices live at the top of `scripts/budget.py`.

## In Codex

Everything below was measured in Claude. Codex's version of the script reads Codex's own records and OpenAI's rates ([pricing](https://learn.chatgpt.com/docs/pricing), 2026-12-27): the value of a point and the cost of an agent are learned from them, and until then they are estimates. Nothing has been replayed on real GPT chats yet.

## Replayed on this PC, 27 December 2026

Each method was given only the past and scored against what then happened.

| What was tested | Result | So |
|---|---|---|
| Plan forecast (`cost.py`), 43 chats | typical error 40%; 23 of 43 cost over a quarter more than forecast. Corrected by the last 20 chats of the same model: 17% and 8 of 43, and 88% stayed under the safe number | the correction is built in |
| Value of a point, 8 windows | highest reading: 6% off. Adding up the changes between readings, as `agent-pace` does: 38% off | highest reading stays |
| Cost of one agent, 89 agents | a fifth cost more than 1.3 to 1.45 times the typical one | likely and safe, not one number |
| Week per 5-hour point, 10 windows | 0.131 | `cost.py` uses 0.13 |
| "Other chats keep their pace", 221 half hours | no better typically (3.0 against 2.8 points off), better on average (4.4 against 5.7) | a warning line, not subtracted |

The plan forecast has not yet been checked on a job sized in advance in small, medium and long.

## Measured on this PC

- **Value of a point:** list-price cost of the window so far, divided by percent used. Readings ran from $0.08 to $0.74 per point. Use on another device or claude.ai moves the meter without appearing here, so the script takes the highest reading. The clean ones sat between $0.51 and $0.74.
- **Not proven:** that the limit weighs Sonnet and Haiku the way list prices do. Every reading so far was almost all Opus.
- **Agents seen:** 89, mostly small Opus and Haiku and medium Opus. A size with under 3 real runs is an estimate, and its safe number is 1.5 times it.

## Claude's own rules for agents

- The instructions Claude Code gives Claude, read in the [published copy](https://github.com/Piebald-AI/claude-code-system-prompts) of 23 December 2026 (not an Anthropic repo) and matched against a live session on this plan: don't start agents unless asked, don't delegate a check you can do inline, brief it like a colleague who just walked in, don't peek or predict, continue an agent that has the context, quote the person's approval in the brief.
- [Prompting Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6): start at medium, reads more than needed, writes short, can treat other agents' warnings as rules.
- [Prompting Opus 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5): give a time budget a little above the time you want. Research teams given one finished considerably sooner at similar quality.
- [Subagents](https://code.claude.com/docs/en/sub-agents), [agent teams](https://code.claude.com/docs/en/agent-teams) (start with 3 to 5) and [workflows](https://code.claude.com/docs/en/workflows) (Pro default: fewer than 5 agents).

## Anthropic's measurements

From the [cost and intelligence guide](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence), on 5.5. [Prices](https://platform.claude.com/docs/en/about-claude/pricing).

- Delegation came out ahead in two cases only: work bigger than one context, and routine work with a few very costly runs. Opus with Sonnet agents cost about a third less than Opus alone, at about the same score.
- Opus on coding: low 87.4%, medium 92.8%, high 95.3%, xhigh 96.7%, at $0.11, $0.21, $0.29 and $0.74 a task.
- Low, with failures redone at high: about 97% for $0.17. It needs a check that catches failures.
- Opus at low scored 34 points lower than medium on finding defects and 13 lower on research.
- Haiku agents on coding cut cost by 32% and the pass rate by about 4 points.

## Studies

- [When to Use Subagents](https://arxiv.org/abs/2609.19759), preprint, revised 21 November 2026: on coding work generic teams scored below one agent; on research they helped. More agents or deeper nesting generally cost more and scored less. A best split of about 3 to 4 pieces.
- [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296), revised April 2026: from 81% better on work that splits to 70% worse on step-by-step planning.

## Built on

- Read again on 27 December 2026, nothing taken but the line about starting agents in turn: [claude-usage-guard](https://github.com/megan-holstein/claude-usage-guard) (a hook that refuses new agents near the limit, one at a time on Pro), [pacekeeper](https://github.com/decentralizeallengineering/pacekeeper), [ccusage](https://github.com/ccusage/ccusage), [Claude-Code-Usage-Monitor](https://github.com/Maciek-roboblog/Claude-Code-Usage-Monitor), [cast-predict](https://github.com/ek33450505/cast-predict).

- [agent-pace](https://github.com/frostney/agent-pace): agents that fit = room left, minus what is running, divided by cost per agent. Read the meter again before adding more.
- [Anthropic's research lead prompt](https://github.com/anthropics/claude-cookbooks/blob/main/patterns/agents/prompts/research_lead_agent.md): number of agents by difficulty.
- [agent-router](https://github.com/vmpartner/agent-router): after a failure, fix the brief or go up one step.
- [claude-code-cloud-audit-loop](https://github.com/BurnyCoder/claude-code-cloud-audit-loop): stop starting work while there is still enough for what is running.
- [Superpowers](https://github.com/obra/superpowers): one agent per independent problem, model always named.
