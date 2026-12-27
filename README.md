# Essentials

**Version 1.4.5** — A Claude Code plugin of 14 cooperating skills that turn rough messages into clear prompts, keep project memory in plain files outside the conversation, verify finished work with recorded evidence, debug root causes, and control context cost.

Pairs with **Essentials Design** (companion visual design plugin).

---

## Architecture

Essentials separates **events**, **triggers**, **judgment**, **computation**, and **storage**:

- **Hooks** (`hooks/`): Deterministic triggers (`SessionStart` via `wake.json`, `UserPromptSubmit` via `user_prompt.py`) that run outside the model.
- **Skills** (`skills/`): 14 focused skills loaded only when needed.
- **Scripts**: Python standard-library-only scripts (`memory.py`, `proof.py`, `cost.py`, `measure.py`, etc.) for deterministic checks, retrieval, and cost calculations.
- **Files**: Plain-text project folders for persistent state, checks, handoffs, and sources.

---

## Included Skills (14)

| Skill | Responsibility | Activation |
| --- | --- | --- |
| `essentials` | Entry relay: routes work to the right skill and maintains the project folder | At the start of real work |
| `prompt-engineer` | Rebuilds rough messages into precise prompts; writes rules and skills | Always on |
| `memory-engine` | Stores facts, decisions, steps, and requests in plain files with provenance | Always on |
| `coordinator` | Notices when another skill would help and offers it once | Always on |
| `handoff` | Calculates whether a new chat costs less and moves work when it does | By moment |
| `internalize` | Saves handed-over material first and organizes each part | By moment |
| `token-optimization` | Achieves the same result in fewer steps and filters noisy output | By moment |
| `debug` | Traces root causes before anything is edited | By moment |
| `proof` | Agrees checks upfront, runs them, and records verifiable evidence | By moment |
| `consultant` | Identifies the primary bottleneck of a project | Offered |
| `x1` | Finds the best current method for a task | Offered |
| `breakdown` | Divides a goal into steps with checks | Offered |
| `director` | Keeps a long run going until completion | Offered |
| `coordinator2` | Improves skills based on what had to be corrected | Offered |

---

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code)
- Python 3 (standard library only — no third-party Python packages required for core scripts)

---

## Installation

### From a local clone

```bash
git clone https://github.com/<your-username>/essentials.git
cd essentials
claude plugin validate .
```

Then install or point Claude Code to the plugin directory according to your Claude Code plugin workflow.

---

## Repository Structure

```text
.
├── .claude-plugin/
│   └── plugin.json          # Plugin manifest (v1.4.5)
├── hooks/
│   ├── hooks.json           # SessionStart and UserPromptSubmit hook definitions
│   ├── user_prompt.py       # Transcript inspection, sizing, and reminders
│   └── wake.json            # SessionStart context injection
├── skills/                  # 14 core skills (SKILL.md, references/, scripts/, templates/)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## License & Attribution

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

- `skills/memory-engine/scripts/icm/` includes components licensed under the MIT License (Copyright (c) 2026 Jake Van Clief); see `skills/memory-engine/scripts/icm/LICENSE`.
