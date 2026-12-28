# Essentials for Codex

Claude's essentials 1.6.3, made to run in Codex 0.180.0. Built on Windows on 2026-12-27; only what 1.6.3 added or changed was tested again. **For testing:** no real GPT has run it yet.

| Open | For |
|---|---|
| [differences.md](differences.md) | every line that differs from Claude's version |
| [tests/results.txt](tests/results.txt) | what each test saw |
| [tests/readable.txt](tests/readable.txt) | whether everything Claude wrote arrives at GPT as written |
| [tests/triggers.json](tests/triggers.json) | 90 requests: for each skill, three that should open it and three that shouldn't. **No real GPT has answered them yet** |

## How it works

- **One source.** `port.py` builds this version from Claude's. All that differs is in `swaps.py`. When a text it changes has moved in Claude's version, it stops and says which one.
- **The rules are Claude's own scripts.** `codex/codex.py` writes what Codex reports in the form those scripts read, and runs them. There is no second set of rules.
- **Tests:** `python -I tests/run.py` breaks each rule in the real Codex, with a pretend GPT and a throwaway home folder, and then takes the check away to see the test fail. It costs nothing and stays off the internet.

- **Readable for GPT:** `python -I tests/readable.py` compares every page, and a project saved by Claude, with what Codex would send to GPT. It found two faults, now solved without changing Claude's words: Codex cuts a page called by name at 8,000 characters (a script adds the rest), and Windows PowerShell garbles signs such as é and × (GPT is told how to read them, and warned when it happens).

- **Which skill opens:** `python -I tests/triggers.py` checks that the list of requests is complete, and `--pretend` that the test can tell a right answer from a wrong one. Both are free. Only `--live` shows what GPT really does. It starts one chat for each request and uses your allowance, so `--live --each 1` begins with 29.
- **At every upload,** [GitHub](../../.github/workflows/codex-port.yml) builds this version again, compares it with what stands here, and runs all the free tests in the real Codex on Windows. It needs no account.

After a change in Claude's version: `python -I port.py`, then the tests. They run without Claude and without GPT.

## Earlier attempts I looked at first

| Attempt | What I found | Taken over |
|---|---|---|
| the GPT copy on GitHub, from Claude's 1.4.5 | rewrote the pages; the hooks only add a reminder | a build script that makes one version from the other |
| Codex's own `Essentials-1.5.9-Codex.zip` | 29% of Claude's words stand in unchanged lines (here 84%), and it has no hooks | nothing; it showed what gets lost |
| [claude-plugin-port](https://github.com/flavien-ia/claude-plugin-port) (909bcad) | runs Claude's hooks as they are, fed in Claude's form | the same idea. These rules also read back the whole chat, which it doesn't give them, so the hooks here keep that record |
| [claude-codex-converter](https://github.com/AlexCodeDev3/claude-codex-converter) (312bf36), [acplugin](https://github.com/tokenRollAI/acplugin) (49d9ba2) | turn files into the other form and list what needs a look | nothing |

## OpenAI's guidelines

| Guideline | Met? | How |
|---|---|---|
| [Skills](https://learn.chatgpt.com/docs/build-skills): name and description at the top, settings in `agents/openai.yaml` | yes | for all 15; `director` can only be started by the person |
| [Descriptions](https://developers.openai.com/plugins/deploy/submission-errors): 1,024 characters at most | yes | the build checks it, and that each says within 200 characters when to use the skill, and what it is not for. The 200 is our own limit; [OpenAI](https://learn.chatgpt.com/docs/build-skills) only says that long lists get shortened |
| [Hooks](https://learn.chatgpt.com/docs/hooks): documented events and answers only, the person trusts them first | yes | nothing goes around the trust step |
| [Hooks](https://learn.chatgpt.com/docs/hooks): Codex's chat file has no fixed form | mostly | read for the size of the chat and, by `meter.py`, for the usage limits and each helper's tokens; when that fails, the notes about big chats and the forecast stop |
| [Hooks](https://learn.chatgpt.com/docs/hooks): no secrets in what a hook writes | mostly | common keys and passwords are hidden in the record; an unusual one can slip through |
| [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md): 32 KB for all such files | yes | the draft is about 3 KB |
| [Plugins](https://developers.openai.com/plugins/build/plugins): the portable `plugin.json` | yes | Codex installs it |
| [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) 1.1c, 3.4: no claim to be OpenAI's, no pushing other plugins aside | yes | the name says neither; `skill-creator` is Codex's own |
| [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) 1.2d, 3.3: no hidden side effects, only the person's task | yes | the plugin's description says what the hooks keep and how to remove it |
| [Usage policies](https://openai.com/policies/usage-policies/) | yes, by my reading | it organizes the person's own work; publishing, spending and deleting stay with them |
| [Public listing](https://developers.openai.com/plugins/deploy/submission) | **no** | see below |

**Why it can't go in OpenAI's public directory as it is:** plugins with hooks aren't taken there. "Essentials" is a single everyday word, which they advise against. It has no privacy policy, no support contact and no verified developer, and it needs Python on a computer, so it wouldn't work on a phone. A public version would be a second edition without hooks. Nobody asked for that, so I didn't make it.

## What is different or left out, and why

| In Claude | Here | Why |
|---|---|---|
| a second model judges whether director may stop | GPT answers the same questions itself, six times at most | Codex skips hooks that ask a model |
| every message is rebuilt | off until `$essentials:prompt-engineer` | decided by the person on 2026-12-27 |
| buttons for the three choices | three numbered lines | normal Codex chats have no question box |
| opening, filing and naming chats | with the app's own tools if they are there, else one block to paste and a suggested title | the Codex tested here has no such tools |
| chat limits of 150k and 250k | 100k and 120k | worked out with OpenAI's prices |
| `measure.py` | left out | Codex doesn't tell a script what each step weighed |
| the filing note comes back every five messages | comes once | Codex gives no sign that a chat was filed |
| pasted text is marked | not marked | so `proof` can't tell a paste from typed words |
| web searches are seen by the hooks | not seen | Codex doesn't send them to hooks |
| the app's tool shows the usage limit | `meter.py` reads it from Codex's record of the last answer, else `/status` | the Codex tested here gives GPT no tool for it. Its app server has `account/rateLimits/read`; not used, as a command would need the network and your login |
| helpers on Haiku, Sonnet or Opus, in dollars | `gpt-6-luna`, `gpt-6.2-sol`, `gpt-6.3-astra`, in credits by [OpenAI's rates](https://learn.chatgpt.com/docs/pricing) | other models |
| what one percent of the limit buys is measured | learned from this PC's records; under 1 credit a percent, no forecast | use in ChatGPT or on another computer moves the same limit without a record here |
| the week's share of a 5-hour window is known | learned once the 5-hour meter has moved 50 points, until then called unknown | OpenAI publishes none |
| helper sizes, effort factors and the steps of a plan are measured | taken from Claude, as estimates | no real GPT runs to measure yet |
| the coordinator lists the chats working on a skill and pauses them | takes them from the project's `now.md`, sends with `codex queue`, says which | the Codex tested here shows no list of chats |

`compare`, `diary`, `higgsfield`, `rsi`, `taste` and `timing` aren't in Claude's essentials pack, so they aren't here either.

## Not tested

- How a real GPT follows the pages. That needs live chats and uses the person's allowance.
- Writing in the Projects folder from Codex's sandbox: in the throwaway Codex the sandbox refused every command.
- The app itself: opening, filing and messaging chats.
- The meter, helper costs and forecast on real GPT use: the tests fed them the pretend GPT's numbers.
- A real Mac or Linux. Its command was run here in Git Bash only.
- `AGENTS.md` together with the plugin, "my projects" compared with Claude's list, and a hook that isn't trusted yet: a safety check of the Claude app stopped that command.

## Install it

```powershell
codex plugin marketplace add AeonChiron/essentials --ref codex-port
```
```powershell
codex plugin add essentials@essentials-local
```

Then trust the hooks in Settings > Hooks, and start a new chat. It needs Python on the computer.

## Get an update

```powershell
codex plugin marketplace upgrade essentials-local
```
```powershell
codex plugin add essentials@essentials-local
```

Changed hooks wait until you trust them again. Start a new chat afterwards.
