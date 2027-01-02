# Essentials

**Version 1.11.1** — A Claude Code plugin of 17 cooperating skills that turn rough messages into clear prompts, keep project memory in plain files outside the conversation, verify finished work with recorded evidence, debug root causes, and control context cost.

Pairs with **Essentials Design** (companion visual design plugin).

## Install

**In your Claude account**, for claude.ai, the desktop app, Cowork and Claude Code. It takes one minute, and you do it once:

1. Open [Customize > Plugins](https://claude.ai/customize/plugins) and choose **Add > Add marketplace**.
2. Enter `AeonChiron/essentials` and add **essentials**.
3. Turn on **Sync automatically**, so each new version reaches your new chats by itself.
4. Start a new chat in Claude Code, Cowork or a claude.ai project. The first answer asks how you want it: a host or none, and auto or custom.

The repository is public, so you need no GitHub account. If you uploaded Essentials as a zip before, remove that copy, so it doesn't run twice. On a Team or Enterprise plan, an owner decides whether you can add a marketplace.

**Only in Claude Code**, on one computer:

```bash
claude plugin install essentials --marketplace AeonChiron/essentials
```

For updates there, open `/plugin`, go to **Marketplaces**, choose **aeonchiron** and turn on auto-update.

The skills work everywhere. The automatic parts, such as the settings line and the stop before something that can't be undone, are hooks: they run in Claude Code, in Cowork and in claude.ai projects, and need Python 3. Like every plugin's hooks, they run commands on your computer, so read [`hooks/`](hooks/) if you want to know what they do.

---

## Architecture

Essentials separates **events**, **triggers**, **judgment**, **computation**, and **storage**:

- **Hooks** (`hooks/`): Deterministic triggers (`SessionStart`, tool calls and `Stop` via `rules.py`, `UserPromptSubmit` via `user_prompt.py`, one question for each message, which skill it needs, via `route.py`) that run outside the model.
- **Skills** (`skills/`): 17 focused skills loaded only when needed.
- **Scripts**: Python standard-library-only scripts (`memory.py`, `proof.py`, `cost.py`, `measure.py`, etc.) for deterministic checks, retrieval, and cost calculations.
- **Files**: Plain-text project folders for persistent state, checks, handoffs, and sources.

---

## Included Skills (17)

| Skill | Responsibility | Activation |
| --- | --- | --- |
| `essentials` | Entry relay: routes work to the right skill and maintains the project folder | At the start of real work |
| `prompt-engineer` | Rebuilds a message when an expert's wording would get a better result; writes rules and skills | Always on |
| `memory-engine` | Stores facts, decisions, steps, and requests in plain files with provenance | Always on |
| `coordinator` | Sorts each message, brings in the right skill, and stops when a check fails | Always on |
| `handoff` | Calculates whether a new chat costs less; tells Claude by itself at the right size; you choose once whether it opens them, asks first, or stays | By moment |
| `internalize` | Saves handed-over material first and organizes each part | By moment |
| `injector` | Joins the best parts of several GitHub repos into one working program, and checks each part in its new place | By moment |
| `token-optimization` | Achieves the same result in fewer steps and filters noisy output | By moment |
| `bug-free` | Traces root causes before anything is edited | By moment |
| `agentbudget` | Fits helper agents to the time and usage limit available | By moment |
| `proof` | Agrees checks upfront, runs them, and records verifiable evidence | By moment |
| `cobra` | The critic: judges with fresh eyes whether finished work is good and to your taste | By moment |
| `consultant` | Identifies the primary bottleneck of a project | Offered |
| `x1` | Finds the best current method for a task | Offered |
| `breakdown` | Divides a goal into steps with checks | Offered |
| `director` | Keeps a long run going until completion | Offered |
| `coordinator2` | Improves a skill as soon as you correct something it did | Offered |

---

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code)
- Python 3 (standard library only — no third-party Python packages required for core scripts)

---

## From a local clone

```bash
git clone https://github.com/AeonChiron/essentials.git
cd essentials
claude plugin validate .
```

Then install or point Claude Code to the plugin directory according to your Claude Code plugin workflow.

---

## Repository Structure

```text
.
├── .claude-plugin/
│   ├── marketplace.json     # Lets an account install and update from this repo
│   └── plugin.json          # Plugin manifest
├── hooks/
│   ├── hooks.json           # Which events run the hooks
│   ├── config.py            # Each person's settings: usual, for one project, or just for one chat
│   ├── user_prompt.py       # Transcript inspection, sizing, and reminders
│   ├── route.py             # Asks which skill each message needs, and looks whether it was opened
│   ├── line.py              # The open requests of a claude.ai project, in one order
│   ├── size.py              # Knows how big a chat is and when a new one costs less
│   ├── workers.py           # The checklist of rules for each skill
│   ├── certify.py           # Checks that a rule is remembered, well placed and worded for its model
│   ├── undo.py              # Knows which steps can't be undone and need the person's words
│   ├── rules.py             # Runs at the start of a chat, around tool calls and before Claude stops
│   └── wake.json            # The text rules.py gives at the start of a chat
├── tests/                   # Runs the hooks the way Claude Code does, on every change
├── skills/                  # 17 core skills (SKILL.md, references/, scripts/, templates/)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Development and evaluation

Essentials evolved from separate skills backed by plain files into a consolidated plugin. Version 1.4.0 brought architectural rework, debugging and verification work; versions 1.4.1–1.4.5 restored a single source and fixed reproduced defects.

The Essentials weekly progress report for 22–27 December 2026 records 404 of 404 tests across the proof, memory, reminder and new-chat suites, and 33 of 33 offline harness tests. Those suites aren't part of this repository; the tests that are here are in `tests/` and run on every change. The report also records 45 skill-ablation and 21 routing stress trials (pp. 4, 51–53).

The trials used scripted replies and do not measure general live Claude performance. The live Claude pilot was prepared but not started; daily token savings and individual skills’ effects on answer quality were unmeasured, and adaptive routing remained experimental.

The report proposes evaluating real-work tasks against a live baseline, comparing matched runs with and without the plugin, removing one skill at a time, and retaining changes that survive independent evaluation. These historical results do not guarantee performance in every installation.

---

## License & Attribution

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

- `skills/memory-engine/scripts/icm/` includes components licensed under the MIT License (Copyright (c) 2026 Jake Van Clief); see `skills/memory-engine/scripts/icm/LICENSE`.
