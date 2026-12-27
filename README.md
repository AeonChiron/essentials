# Essentials

**Version 1.4.5** - Fourteen cooperating skills that turn rough messages into clear prompts, keep durable project state, verify finished work with recorded evidence, debug root causes, and control context cost. The original Claude Code edition remains intact; the OpenAI adapter is a separate release candidate optimized for GPT-6.3 Astra, ChatGPT and Codex.

Pairs with **Essentials Design** (companion visual design plugin).

## Choose your edition

| Edition | Use |
| --- | --- |
| Claude Code | Original root plugin, unchanged |
| OpenAI | Portable hook-free native Agent Plugin package for eligible ChatGPT/OpenAI installs |
| Codex | Native local plugin with compatible manifest and marketplace |
| Codex + hooks | Optional local-only hook edition; trust and test separately |
| Manual / universal | Install compatible skill folders, or supply selected skills as project instructions where supported |

The OpenAI editions retain all fourteen responsibilities while using the host's native capabilities rather than emulating Claude-specific transcript hooks or cost assumptions. See [OpenAI installation, behavior and validation](docs/OPENAI.md) for the build, installation, capability matrix, and evaluation status. The remaining architecture and activation table describe the original Claude edition.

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

## Development and evaluation

Essentials evolved from separate skills backed by plain files into a consolidated plugin. Version 1.4.0 brought architectural rework, debugging and verification work; versions 1.4.1–1.4.5 restored a single source and fixed reproduced defects.

The Essentials weekly progress report for 22–27 December 2026 records 404 of 404 tests across the proof, memory, reminder and new-chat suites, and 33 of 33 offline harness tests. It also records 45 skill-ablation and 21 routing stress trials (pp. 4, 51–53).

The trials used scripted replies and do not measure general live Claude performance. The live Claude pilot was prepared but not started; daily token savings and individual skills’ effects on answer quality were unmeasured, and adaptive routing remained experimental.

The report proposes evaluating real-work tasks against a live baseline, comparing matched runs with and without the plugin, removing one skill at a time, and retaining changes that survive independent evaluation. These historical results do not guarantee performance in every installation.

---

## License & Attribution

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

- `skills/memory-engine/scripts/icm/` includes components licensed under the MIT License (Copyright (c) 2026 Jake Van Clief); see `skills/memory-engine/scripts/icm/LICENSE`.
