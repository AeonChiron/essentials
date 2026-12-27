# Essentials for GPT-6.3, ChatGPT and Codex

The original Claude v1.4.5 plugin is the canonical behavioral source. The OpenAI port deliberately preserves its fourteen workflow responsibilities, shared resources, project store and proof format while changing platform-specific mechanisms. This is release candidate `0.1.0-rc.1`, not a claim of live behavioral equivalence.

## Build once, choose your host

Python 3.11+ (standard library) is required to build and run the optional helpers. Install the relevant host separately. From the repository root:

```sh
python -I ports/openai/port.py --target all
python -I ports/openai/tests/test_port.py
```

This creates deterministic ZIPs under `dist/` and a local marketplace for the default hook-free Codex edition. The builder will refuse stale/conflicting outputs; use a fresh `--out` directory after source changes. Each distribution contains a content manifest. `targets.json` accounts for every original skill file, with a source hash, adaptation mode and reason.

### ChatGPT / OpenAI native plugin

`dist/essentials-openai.zip` is the portable root-manifest Agent Plugin edition. Submit this hook-free package via the OpenAI plugin publishing workflow if your account/workspace supports it; the publisher and directory review determine availability. It is not already published or approved. See [Agent Plugins](https://developers.openai.com/plugins) and [Skills](https://developers.openai.com/plugins/build/skills). Where a ChatGPT workspace supports individual skill import, use the corresponding skill directories from the extracted package. Use its supported native install mechanism; ZIP import is not assumed to be exposed for all accounts.

### Codex native local plugin (recommended for coding)

Use a supported current Codex CLI. For GPT-6.3 Astra with ChatGPT sign-in, OpenAI documents CLI 0.177.1 or newer. Use the model picker in the desktop app or `/model` in the CLI to select the model if available; selecting a model is up to the user.

```sh
codex plugin marketplace add /absolute/path/to/essentials/dist
codex plugin add essentials@essentials-local
```

On Windows replace the first path with your actual quoted absolute path, e.g. `"C:\Projects\essentials\dist"`. The marketplace registers the `dist/codex` plugin. Verify Essentials appears in the installed plugins and that its 14 skills are discoverable. Start a new session if the client requires it. Do not install duplicate editions simultaneously. Follow [Codex plugins](https://developers.openai.com/codex/plugins) for your current client.

### Optional local Codex hooks

Public OpenAI directory distribution cannot include lifecycle hooks. Build the separate local-only variant into a fresh directory. Do not publish this variant or install it alongside the default edition.

```sh
python -I ports/openai/port.py --target codex-hooks --out dist-hooks
codex plugin marketplace add /absolute/path/to/essentials/dist-hooks
codex plugin add essentials@essentials-hooks-local
```

Inspect and trust the actual hook configuration in Codex (`/hooks`) only if desired. In the intended project directory arm a fresh probe using the distributed script: `python -I /absolute/path/to/dist-hooks/codex-hooks/hooks/probe.py arm`. Start a new trusted Codex session in that directory, send a normal prompt, and run the same script with `check` within 15 minutes. Both real hook receipts must belong to the same fresh session; a direct invocation with synthetic input does not verify installation. The hook scripts do not inspect prompts, private traces or conversation history. The `SessionStart` event injects a small routing reminder; `UserPromptSubmit` only records an event when a probe has been armed. This avoids reintroducing an always-on transcript-scanning harness. The local hooks are optional and have not yet been validated in a real authenticated session.

### Ready-made packages

`ports/openai/packages/` holds the built files, based on Essentials 1.4.5:

- `essentials-universal-skill.zip`: one skill with everything inside, for ChatGPT or any host that takes a single skill
- `essentials-codex.zip`: Codex plugin without hooks (recommended)
- `essentials-codex-hooks.zip`: Codex plugin with optional local hooks
- `essentials-openai.zip`: portable OpenAI plugin

### Manual / universal skills

When a native plugin is not available, use the hook-free Codex distribution's `skills/` directory in a host that supports Agent Skills. For Codex repository skills, choose the intended `.agents/skills` destination. The optional installer is non-destructive by default:

```sh
python -I dist/codex/install_skills.py --dest /absolute/project/.agents/skills
python -I dist/codex/install_skills.py --dest /absolute/project/.agents/skills --apply
```

It refuses collisions with unmanaged or modified skills; a managed update additionally needs `--update`. It prints a transaction backup path. To preview rollback use `--rollback /absolute/backup` with the same `--dest`, then add `--apply` to execute. Unrelated skills are untouched. Restart/discover skills using host-specific instructions. Avoid mixing manual folders with the installed plugin. If the host cannot install skills, give it the relevant `SKILL.md` and referenced material as project files/instructions. Optionally merge `AGENTS.example.md` into existing project guidance; do not overwrite existing instructions. Scripts and persistence work only when the host exposes the necessary execution and file tools. This fallback is not a native installation or a guarantee of automatic activation.

## Preserved behavior and host-specific changes

| Original responsibility | GPT-aware implementation |
| --- | --- |
| `essentials`, `coordinator` | Selective routing, one lead skill, native tools, outcome-oriented planning, no cascade for trivial tasks. |
| `prompt-engineer` | Clarify real ambiguity and reusable prompts; preserve intent, avoid rewriting every message. |
| `memory-engine`, `internalize`, `handoff` | Durable plain-file state, provenance and requests, ICM format, explicit artifacts. Default scoped `.essentials/projects` or an explicitly selected `PROJECTS_HOME`. No private transcript dependence. |
| `token-optimization` | Target real efficiency, avoid redundant skill loading, preserve useful output, use reported usage rather than Claude-specific price or cache estimates. |
| `debug`, `proof` | Reproduce, isolate, two-strike premise check, red/green, negative controls, artifact fingerprint and evidence records. Native JSON argv supports execution without Bash. Use visual inspection and native tool evidence when exposed. |
| `consultant`, `x1`, `breakdown` | Evidence-grounded bottleneck, current best method and dependency-ordered milestones. |
| `director` | Bounded, user-authorized continuation with native task state and explicit stop conditions, not forced operator simulation. |
| `coordinator2` | Correction-driven improvement, regression gates, separate holdout and reversible decisions; no automatic publication of self-generated changes. |

The profile in [gpt-guidance.md](../ports/openai/gpt-guidance.md) records official GPT-6.3 API and UI guidance. ChatGPT and Codex have different tool surfaces even when the model is the same: a native ChatGPT artifact receipt, actual rendered visual or uploaded video inspection can be relevant evidence; Codex workspace tests and real diffs are appropriate for code. The same evidence discipline applies. No assumption is made about access to a feature, private reasoning, model internals, transcripts, exact token counts, context windows, background tasks or delegation. Respect the user's actual model and effort; don't switch settings as a skill default.

## Verification and release gates

- Offline tests cover deterministic builds, source drift, parser constraints, scoped state, real proof controls, hook receipt logic, and installer/rollback safety. CI runs on Windows and Linux with Python 3.11 and 3.12; its result is separate from a local run.
- The Claude edition's skill and hook bytes are unchanged. Original tests/results are not evidence of OpenAI model performance.
- Use [the benchmark lab](../ports/openai/benchmarks/README.md) for matched live runs of native versus adapted skill behavior with the same model and effort. Add separate ChatGPT UI trials (visual/document artifacts, quick questions, persistent work and failure recovery), and separate hook-backed trials. Record activation, deliverable quality, regression and observed cost; unknown is not a pass. Do not claim savings before measurement. Review and freeze holdout before tuning.
- Native local installation, live trust/activation, ChatGPT directory review, and task-level quality are distinct checks. RC status stays in place until the intended target is verified. Public plugin approval, live efficacy, and automatic parity across every host are not guaranteed.

## Maintaining the port

When original skill files change, `port.py` deliberately fails until every new or changed source is reviewed, with a corresponding adaptation and updated SHA-256 pin. Review semantic parity, test both editions, and build a fresh directory. Keep target-only changes under `ports/openai/`. Never blindly replace Claude names with GPT names or silently remove a behavior. Use explicit release notes and benchmark evidence for tradeoffs. The version in plugin manifests follows the original `source_version`; the port revision is documented separately in its build manifest and notes.
