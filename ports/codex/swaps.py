"""Everything that differs between Claude's essentials and the one for Codex: {file: [(old, new)]}.

Only what Codex can't run, or what is not true there, is here. port.py stops when an old text is gone from the original,
so a change in Claude's version is never lost or covered up in silence.
"""
F = "<this skill's folder>"          # the model knows it: Codex names the path of every page it opens
NOTE = f"`{F}` in a command is the folder this page is in; write it out in full.\n\n"

HOST = ("sys.path.insert(0, str(Path(__file__).resolve().parents[3] / \"hooks\"))\n"
        "import host  # noqa: E402,F401  where Codex keeps the record of the chats\n")

SWAPS = {
    # ---------- the rule scripts: words, prices and places; no rule is changed ----------
    "hooks/user_prompt.py": [
        ("BREAK_MINUTES = 60          # how long a subscription keeps a main chat cached",
         "BREAK_MINUTES = 60          # OpenAI keeps a chat cached for at least 30 minutes; after an hour it is most likely gone"),
        ("BREAK_TOKENS = 150_000", "BREAK_TOKENS = 100_000      # read again from nothing: about 20 credits with GPT-6.3 Astra"),
        ("SUBJECT_TOKENS = 150_000", "SUBJECT_TOKENS = 100_000    # from here a new chat is no dearer, by cost.py with OpenAI's rates"),
        ("PART_TOKENS = 250_000", "PART_TOKENS = 120_000       # from here it is a little cheaper"),
        ("NEW_TAB_TOKENS = 64_000     #", "NEW_TAB_TOKENS = 22_000     # 7k new in an empty chat here, 15k for the handoff:"),
        ("FILE_AGAIN = 5              # messages before the filing note comes back",
         "FILE_AGAIN = 10 ** 9        # the filing note comes once: Codex gives no sign that a chat was filed"),
        ('SEEN = OUT / "seen"\n', 'SEEN = OUT / "seen"\n'
         'SHARED = next((p for p in [Path.home() / ".claude" / "handoffs" / "seen"] if p.is_dir()), SEEN)     # who has which file, for Claude and GPT together\n'),
        ('    "Background (from the session that started this one)", "Written by Claude",', '    "Background (from the session that started this one)", "Written by Claude", "Written by GPT",'),
        ("|claude plugin|", "|(?:claude|codex) plugin|"),
        ('REBUILDS = ("prompt-engineer", "essentials", "memory-engine")    # real work: opening one of these switches rebuilding on',
         'REBUILDS = ()               # in GPT rebuilding is optional: only the person switches it on, by typing $essentials:prompt-engineer (decided 2026-12-27)'),
        ('TYPED = re.compile(r"/(?:essentials:)?(?:" + "|".join(REBUILDS) + r")(?!\\S)")', 'TYPED = re.compile(r"[/$](?:essentials:)?prompt-engineer(?!\\S)")'),
        ('parts.append("## Claude\'s last answer\\n\\n"', 'parts.append("## The last answer\\n\\n"'),
        ("open the internalize skill with the Skill tool before any other work", "open the internalize skill before any other work"),
        ("so Claude would have to process all of it again", "so GPT would have to process all of it again"),
        ("New tab: paste this there. Your message is already in it.\\n/handoff pick up", "New chat: paste this there. Your message is already in it.\\n$essentials:handoff pick up"),
        ("times as much as starting a new tab.", "times as much as starting a new chat."),
        ('prompt.lower().startswith("/handoff")', 'prompt.lower().startswith(("/handoff", "$handoff"))'),
        ("isn't known to be in a sidebar section. Look with get_session \\\"self\\\". \"\n            \"If its group is null, file it now, by \\\"File it\\\" in the handoff skill.\"",
         "isn't known to be in its project. \"\n            \"File it by \\\"File it\\\" in the handoff skill. If you have no tool for that, tell the person in one line which project and title it should get.\""),
        ('re.match(r"/(?:essentials:)?(?:essentials|memory-engine)(?!\\S)", prompt)', 're.match(r"[/$](?:essentials:)?(?:essentials|memory-engine)(?!\\S)", prompt)'),
    ],
    "hooks/rules.py": [
        ('text + ("" if skill == "essentials" else "\\n\\nThis is real work, so load prompt-engineer too: "\n'
         '                                                            "every message of theirs longer than a sentence is rebuilt."))', "text)"),
        ('up.SEEN / "who-has.json"', 'up.SHARED / "who-has.json"'),
        ("the project's now.md, or ListAgents. ", "the project's now.md, or ask the person. "),
        ('(up.HOME / "skills")', '(Path.home() / ".claude" / "skills")'),
        ('"systemMessage": "Claude was sent back twice', '"systemMessage": "GPT was sent back twice'),
        ('replace("The request: $ARGUMENTS\\n\\n", "")',
         'replace("The request: what the person wrote with `$essentials:token-optimization`, or else their last message.\\n\\n", "")'),
        ('.replace("${CLAUDE_SKILL_DIR}", (SKILLS / "token-optimization").as_posix())',
         '.replace("<this skill\'s folder>", (SKILLS / "token-optimization").as_posix())'),
    ],
    "skills/handoff/scripts/cost.py": [
        ("REREAD, WRITE, ANSWER = .05, 2, 5              # against one new token of input, Opus 5.6, one-hour cache",
         "REREAD, WRITE, ANSWER = .05, 1, 5              # against one new token of input: GPT-6.3 Astra, 10, 200 and 1,000 credits per million"),
        ("SHARED, FRESH = 41e3, 48e3                     #", "SHARED, FRESH = 11e3, 7e3                      # measured in three real Codex chats here:"),
        ("LIMIT, AFTER, NEW_AFTER = 365e3, 155e3, 107e3  #", "LIMIT, AFTER, NEW_AFTER = 245e3, 45e3, 34e3    # not measured in Codex yet:"),
        ("DOLLARS, POINT, WEEK = 4e-6, .72, .13          # per unit; per 1% of the 5-hour limit; weekly % per that 1%",
         'sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agentbudget" / "scripts"))\n'
         "sys.dont_write_bytecode = True\n"
         "import meter  # noqa: E402  Codex's records and prices\n"
         "DOLLARS, POINT, WEEK = meter.unit(), None, meter.week()      # credits per unit; a point and the week are read from the records"),
        ("NEW_FROM, SPARE = 150e3, 5", "NEW_FROM, SPARE = 100e3, 5"),
        ('for k in ("opus", "sonnet", "fable", "haiku") if k in v[-1][2]', 'for k in ("astra", "sol", "terra", "luna") if k in v[-1][2]'),
        ("    likely, safe, point, how = learned()\n",
         "    likely, safe, point, how = learned()\n    if not point:\n        sys.exit(f\"No forecast: {how}. Plan without one, and say so.\")\n"),
        ('week = "" if a.week is None else', 'week = "" if a.week is None or not WEEK else'),
        ('over {rows[-1][3]} window(s), {total * WEEK:.0f}% of the week{week}.")',
         'over {rows[-1][3]} window(s), " + (f"{total * WEEK:.0f}% of the week{week}." if WEEK else "its share of the week isn\'t known yet."))'),
        ("if a.week is not None and a.week + total * WEEK > 100:", "if a.week is not None and WEEK and a.week + total * WEEK > 100:"),
        ("    import user_prompt\n", "    import host  # noqa: F401  where Codex keeps the record of the chats\n    import user_prompt\n"),
        ("        points = c * DOLLARS / POINT\n", ""),
        ('about {points:.0f}% of a 5-hour limit, {points * WEEK:.1f}% of the week")', 'about {c * DOLLARS:.0f} credits with this chat\'s model")'),
    ],
    "skills/agentbudget/scripts/budget.py": [
        ('--plan "opus:medium*2, sonnet:small*3"]', '--plan "sol:medium*2, luna:small*3"]'),
        ('for model in ("haiku", "sonnet", "opus", "fable"):', "for model in PRICE:"),
        (r'r"(haiku|sonnet|opus|fable)(?:@(\w+))?', r'r"(astra|sol|terra|luna)(?:@(\w+))?'),
        ("e.g. sonnet@high:medium*3", "e.g. sol@high:medium*3"),
        ('print(f"One point is about ${point:.2f} at list price ({len(per)} readings on this PC, "\n          f"range {min(per, default=0):.2f} to {max(per, default=0):.2f})")',
         'print(f"One point is about {point:.0f} credits ({len(per)} readings on this PC, "\n          f"range {min(per, default=0):.0f} to {max(per, default=0):.0f})")'),
        ('\nif __name__ == "__main__":\n',
         "\n# Codex's records, models and prices in place of Claude's: meter.py beside this file.\n"
         "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nsys.dont_write_bytecode = True\nimport meter  # noqa: E402\n"
         "globals().update(history=meter.history, price=meter.price, PRICE=meter.PRICE, point_value=meter.point_value, this_chat=meter.this_chat)\n"
         '\nif __name__ == "__main__":\n'),
    ],
    "skills/coordinator2/scripts/history.py": [
        ('ROOT = Path(os.environ.get("CLAUDE_CONFIG_DIR")', HOST + 'ROOT = Path(os.environ.get("CLAUDE_CONFIG_DIR")'),
        ('"""Read Claude Code chats back:', '"""Read Codex chats back, from the record the hooks keep:'),
        ('description="Read Claude Code chats back."', 'description="Read Codex chats back."'),
        ('"the person stopped Claude"', '"the person stopped GPT"'),
        ("CLAUDE, JUST BEFORE:", "GPT, JUST BEFORE:"), ("(typed while Claude was working)", "(typed while GPT was working)"),
        ("Claude had said: ...", "GPT had said: ..."), ("characters of Claude's last answer", "characters of GPT's last answer")],
    "skills/proof/scripts/proof.py": [
        ('CHATS = Path(os.environ.get("CLAUDE_CONFIG_DIR")', HOST + 'CHATS = Path(os.environ.get("CLAUDE_CONFIG_DIR")'),
        ('"Written by Claude in another chat")', '"Written by Claude in another chat", "Written by GPT in another chat")')],
    "skills/proof/templates/page.html": [
        ("Claude didn't write the result, but it did choose the command", "GPT didn't write the result, but it did choose the command"),
        ("means Claude looked and described it", "means GPT looked and described it"), ("A second Claude has to check it too", "A second helper has to check it too")],

    # ---------- the pages ----------
    "skills/essentials/SKILL.md": [
        ("this should feel like ordinary Claude,", "this should feel like ordinary Codex,"),
        ("| prompt-engineer | rebuilds every message longer than a sentence into a clear prompt, and writes every rule and skill |",
         "| prompt-engineer | writes every rule and skill, and rebuilds their messages into clear prompts once they switch that on |"),
        ("skill-creator *(Anthropic's, listed as `anthropic-skills:skill-creator`)*", "skill-creator *(Codex's own, listed as `skill-creator`)*"),
        ("Load `prompt-engineer` and `memory-engine` with the Skill tool as soon as essentials opens, and every other skill only at its moment.",
         "Open `memory-engine` as soon as essentials opens, and every other skill only at its moment, by reading its `SKILL.md`."),
        ("- prompt-engineer stays on for the whole conversation. Rebuild every message of theirs that is longer than a sentence with it, the way its page describes.",
         "- Rebuilding their messages is off until they type `$essentials:prompt-engineer`. From then on, rebuild every message of theirs that is longer than a sentence, the way its page describes, until they say \"stop rewriting\"."),
        ("coordinator2 checks it against its Opus 5.6 page", "coordinator2 checks it against its page for the model"),
        ("before new work in a big chat, and before you finish.", "before new work in a big chat, and before you finish. They run only once the person has trusted them in Settings > Hooks."),
    ],
    "skills/essentials/references/add-a-skill.md": [
        ("holds it against its Opus 5.6 page before it is saved", "holds it against its page for the model before it is saved"),
        ("which Anthropic keeps up to date, so", "which comes with Codex, so"),
        ("because that is all Claude sees before the page opens", "because that is all GPT sees before the page opens"),
        ("connect its own script under `hooks` at the top of the page. Asking Claude to remember it isn't enough.",
         "connect its script in the pack's hooks. Asking GPT to remember it isn't enough."),
        ("Build the plugin with `python -I ~/.claude/essentials-plugin/build.py`, after adding the skill to its list and raising the version. Save it to their account with `SavePlugin`, then look with `ListPlugins` and tell them what is there now.",
         "The originals in `~/.claude/skills` feed both versions, so edit those. Build Claude's plugin with `python -I ~/.claude/essentials-plugin/build.py`, after adding the skill to its list and raising the version, then the one for Codex with `python -I ~/Projects/my-system/gpt-version/port/port.py`. Ask before you install it, with `codex plugin add essentials@essentials-local`. Then look with `codex plugin list`, tell them what is there now, that changed hooks wait for their trust in Settings > Hooks, and that Claude's own copy is saved from Claude."),
    ],
    "skills/prompt-engineer/SKILL.md": [
        ("hook or CLAUDE.md. Not for", "hook or AGENTS.md. Not for"),
        ("From here to the end of the chat, show the rebuilt prompt",
         "This is off in Codex until the person types `$essentials:prompt-engineer`. If they did, then from there to the end of the chat, show the rebuilt prompt"),
        ("**Trust Claude with the how.**", "**Trust the model with the how.**"),
        ("## For Claude Opus 5.6, only when it applies\n", "## For the model that will run it, only when it applies\n\n"
         "**GPT-6.3:** for a run nobody watches, say how the result is verified, leave room to try another way, and have it ask before it hands over something else than was asked. For long work, say how often you want an update. For text that others will read, name the reader and the purpose.\n\n**Claude Opus 5.6:**\n"),
        ("agent, hook or CLAUDE.md? Read", "agent, hook, AGENTS.md or CLAUDE.md? Read"),
        ("Writing a prompt for an app or script that calls Claude through the API, or moving one to another model? Load the `claude-api` skill first. It is large, so leave it closed for anything else.",
         "Writing a prompt for an app or script that calls GPT through the API, or moving one to another model? Use Codex's own `openai-docs` skill first."),
    ],
    "skills/prompt-engineer/references/claude-code-skills.md": [
        ("Sources: Anthropic's [prompt audit]", """## When GPT runs it in Codex

The person's originals run in both apps, so the text above still counts. For Codex, know this too (checked 2026-12-27):

- Codex shows only the names of skills until one is opened. The pack's start-up note adds the descriptions, so the main use still goes first there. A description may hold 1,024 characters.
- It reads only `name` and `description` at the top of a page. Who may start a skill goes in `agents/openai.yaml` (`allow_implicit_invocation: false`), and hooks go in the plugin.
- `${CLAUDE_SKILL_DIR}`, `$ARGUMENTS` and lines that start with `!` do nothing. `port.py` turns them into plain words, and stops when it meets something new.
- A rule for every session goes in `~/.codex/AGENTS.md`. All such files together are cut off at 32 KB.
- GPT starts helpers only when the person, `AGENTS.md` or a skill asks for them, so a skill that needs one has to say so.
- With GPT-6.3, start from the text that exists, take out broad rules about form one at a time, and compare on the same tasks. Leave it room to disagree with evidence, and say how a result is verified.

Sources: OpenAI's [skills](https://learn.chatgpt.com/docs/build-skills), [hooks](https://learn.chatgpt.com/docs/hooks), [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and [GPT-6.3 guide](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) · Anthropic's [prompt audit]"""),
    ],
    "skills/coordinator2/references/fit-for-opus-5.6.md": [
        ("# Does this skill fit Opus 5.6 and Claude Code?\n", "# Does this skill fit Opus 5.6 and Claude Code?\n\nThe person's skills run in Claude and in Codex. For GPT, hold the text against [When GPT runs it in Codex](#when-gpt-runs-it-in-codex) as well.\n"),
        ("\n## How it is laid out (ICM)", """
## When GPT runs it in Codex

| Look for | Change it to |
|---|---|
| A tool only one of the apps has (buttons, opening or filing a chat, saving a plugin) | what has to happen, then the way for each app, and what to do without the tool |
| `${CLAUDE_SKILL_DIR}`, `$ARGUMENTS`, a line that starts with `!` | fine in the originals; `port.py` turns them into words |
| Prices, chat sizes, cache times | the numbers of the app that runs it |
| Broad rules about form that GPT follows by itself | nothing, one at a time, compared on the same task |
| A run nobody watches | how the result is verified, and to ask before handing over something else than was asked |

## How it is laid out (ICM)"""),
    ],
    "skills/coordinator2/SKILL.md": [
        ("Also checks whether a skill fits Opus 5.6.", "Also checks whether a skill fits the model that runs it (GPT-6.3 or Opus 5.6)."),
        ("if a skill is optimized for 5.6.", "if a skill is optimized for the model."),
        ("the length, the fit with Opus 5.6 |", "the length, the fit with the model |"),
        ("prompt-engineer's guide opened by itself. If it isn't here, stop and say so:\n\n!`python -I \"${CLAUDE_SKILL_DIR}/scripts/guide.py\"`",
         "Open prompt-engineer's guide now:\n\n`python -I \"${CLAUDE_SKILL_DIR}/scripts/guide.py\"`"),
        ("If they only ask whether a skill fits Opus 5.6, skip the chats:", "If they only ask whether a skill fits the model, skip the chats:"),
        ("or against how Claude Code loads skills |", "or against how the app loads skills |"),
        ("it is one line in `~/.claude/CLAUDE.md`.", "it is one line in the standing rules: `~/.codex/AGENTS.md` for GPT, `~/.claude/CLAUDE.md` for Claude."),
        ("A folder directly in `~/.claude/skills/` is theirs. Edit it there.", "A folder directly in `~/.claude/skills/` is theirs, and the original for Claude and Codex both. Edit it there, then build both by step 8 of `essentials`' `references/add-a-skill.md`."),
        ("Anything under `skills/synced/` or a `plugin_...` folder is a download from their claude.ai account, and edits there are lost. Copy the whole plugin folder somewhere of its own, edit that, and save it with the SavePlugin tool, which asks them itself. Without that tool, give them the edited folder to upload.",
         "Anything under `.codex/plugins/cache/` or `skills/synced/` is an installed copy, and edits there are lost."),
        ("Hold it once more against the 5.6 page and test its links.", "Hold it once more against that page and test its links."),
    ],
    "skills/coordinator2/references/three-layers.md": [("led Claude there.", "led the model there.")],
    "skills/coordinator/SKILL.md": [
        ("Give three choices, as buttons when the app has them, otherwise in the same line. Put the one you recommend first,", "Give three choices as numbered lines, 1 to 3, so they can answer with a number. Put the one you recommend first,"),
        ("`director` can't be started by Claude. After a yes, have them type `/director finish this project`.", "`director` starts only when they type it. After a yes, have them type `$essentials:director finish this project`."),
    ],
    "skills/coordinator/references/between-chats.md": [
        ("`ListAgents` shows the open chats and which are busy. Before you change a file another chat may be working on, search the project's chat records in `~/.claude/projects` for its path, with file names only as the result. If another chat has it, or an edit is refused because the file changed, ask the owner first.",
         "A script stops the first edit of a file that another chat, in Codex or in Claude, changed in the last hour. When that happens, look in the project's `now.md` what that chat is doing, and ask its owner or the person first. No tool here shows which chats are busy."),
        ("A chat you started reports by itself; for another, use `notify_when_idle`. Don't answer", "A helper you started reports by itself; another chat writes its result in the project's files. Don't answer"),
        ("In Codex, `codex queue --thread", "To send one, `codex queue --thread"),
        ("Once it is saved and they have decided on it, tell the same chats to carry on from it.",
         "Once it is saved and they have decided on it, tell the same chats to carry on from it. No tool here lists the chats or says which are busy: take them from the project's `now.md`, send each the note with `codex queue` (below), and tell the person which ones you asked."),
    ],
    "skills/coordinator/references/whole-picture.md": [
        ("`token-optimization`'s `measure.py` counts what they cost,", "`handoff`'s `cost.py` gives the size of this chat,"),
        ("Read the project's `now.md` and look with `ListAgents` which chats are busy.", "Read the project's `now.md`."),
        ("once the person has typed `/director`;", "once the person has typed `$essentials:director`;"),
        ("and use `ListAgents` for the open chats. Then", "and take the chats from the two. Then"),
        ("pinned at the top of the sidebar and titled", "pinned by the person at the top of the sidebar and titled"),
        ("open a new control room, pin it, and unpin the old one.", "open a new control room, and have them pin it instead of the old one."),
    ],
    "skills/consultant/SKILL.md": [("(the person, Claude, a skill,", "(the person, GPT, a skill,")],
    "skills/consultant/references/delegation.md": [
        ("| A scheduled Claude task |", "| A scheduled task in Codex |"), ("| Claude with the matching skill |", "| GPT with the matching skill |"),
        ("| Claude, here |", "| GPT, here |"), ("| A subagent |", "| A subagent, asked for by name |")],
    "skills/agentbudget/SKILL.md": [
        ("Claude Code tells you not to start agents, or set their effort, unless the person asks.",
         "Codex starts helpers only when asked, and picks their model only when told to."),
        ("Get the live meter with the app's `get_usage` tool. Where it doesn't exist, ask for the 5-hour line of `/usage`.",
         "Get the newest reading with `python -I \"${CLAUDE_SKILL_DIR}/scripts/meter.py\"`. It comes from the last answer Codex saved, on a ChatGPT plan. When it prints no reading, ask for the 5-hour line of `/status`."),
        ("- A full 5-hour window is about 13% of the weekly limit on this Pro plan (10 windows, measured 27 December 2026). If the week is tighter, the week sets the cap.",
         "- `meter.py` also prints what share of the week one full 5-hour window takes, once it has seen enough. If the week is tighter, the week sets the cap."),
        ("mostly cheap re-reading. Say that this is rough.", "mostly cheap re-reading (measured in Claude). Say that this is rough."),
        ("Always pass both. An agent with no model set gets this chat's model.",
         "Always pass both to `spawn_agent`, as `model` and `reasoning_effort`. An agent given neither gets this chat's."),
        ("""| Fetch pages, find files, pull out facts by a rule you spell out | `haiku`, low or medium. Almost free while its reading stays under 100,000 tokens, five times the price above that |
| Build from a clear brief, read a lot and conclude, first review | `sonnet` medium; high for code |
| Unclear cause, design, code across many files, final check | `opus` medium |
| The one piece where a mistake is expensive | `opus` high |
| Short side question that needs this chat's history | `fork`: it shares this chat's cache, but always runs on this chat's model |
""", """| Fetch pages, find files, pull out facts by a rule you spell out | `gpt-6-luna` high |
| Build from a clear brief, read a lot and conclude, first review | `gpt-6.2-sol` medium; high for code |
| Unclear cause, design, code across many files, final check | `gpt-6.3-astra` medium |
| The one piece where a mistake is expensive | `gpt-6.3-astra` high |
| Short side question that needs this chat's history | `fork_turns: "all"` hands it this chat to read; otherwise pass `"none"` and put all it needs in the brief |
"""),
        ("""- `opus` low only where a test or script can catch a failure, then redo just the failures at high. It missed far more in searching and research.
- `xhigh` and `max` cost several times more for a point or two. `fable` costs twice as much as Opus. Use these only when the person asks.
- These rankings were measured on 5.5. For 5.6 Anthropic only says to start at medium, because a level no longer means the same amount of thinking.
""", """- `list_agent_models` shows what this account can start. In the script's commands the four are `astra`, `sol`, `terra` and `luna`.
- `low` only where a test or script can catch a failure, then redo just the failures at high.
- `xhigh`, `max` and `ultra` cost much more. Use these only when the person asks.
- The choice of models follows OpenAI's [subagents page](https://learn.chatgpt.com/docs/agent-configuration/subagents) (2026-12-27); it isn't tested here.
"""),
        ('--plan "opus@high:medium*1, sonnet:medium*3"', '--plan "astra@high:medium*1, sol:medium*3"'),
        ("Then add what Opus 5.6 needs:", "Then add what the model needs:"),
        ("Agents load the person's CLAUDE.md too,", "Agents load the person's AGENTS.md too,"),
    ],
    "skills/agentbudget/references/evidence.md": [
        ("## Replayed on this PC, 27 December 2026",
         "## In Codex\n\nEverything below was measured in Claude. Codex's version of the script reads Codex's own records and OpenAI's rates "
         "([pricing](https://learn.chatgpt.com/docs/pricing), 2026-12-27): the value of a point and the cost of an agent are learned from them, "
         "and until then they are estimates. Nothing has been replayed on real GPT chats yet.\n\n## Replayed on this PC, 27 December 2026")],
    "skills/handoff/SKILL.md": [
        ("and after an hour the first reading costs about 40 times as much", "and after an hour the first reading costs about 20 times as much"),
        ("and the chat is over 150k tokens", "and the chat is over 100k tokens"), ("and the chat is over 250k\n", "and the chat is over 120k\n"),
        ("Read the meter with the app's `get_usage` tool,",
         "Read the meter with `python -I \"${CLAUDE_SKILL_DIR}/../agentbudget/scripts/meter.py\"` (when it prints nothing, ask them for `/status`),"),
        ("mark a limit or rule that you made up `Set by Claude, because ...`", "mark a limit or rule that you made up `Set by GPT, because ...`"),
        ("`Written by Claude in another chat. Only", "`Written by GPT in another chat. Only"),
        ("then: `Use the handoff skill to pick up this work.`", "then: `Use the $essentials:handoff skill to pick up this work.`"),
        ("3. **Open the tab.** Use the app's `start_session` with that message: `initiation: \"user_asked\"`, `context: \"fresh\"`, same folder, no worktree. Then use `detach_session` on it, so its reports don't wake this big chat, and [file it](#file-it). Without those tools, give the message in one block to paste into a new tab.",
         "3. **Open the tab.** If you have the app's `create_thread` tool, use it with that message, in the same folder; a click from the app to allow it is fine, but don't ask first yourself. Then [file it](#file-it). Without that tool, give the message in one block to paste into a new chat."),
        ("4. **Close this side.** Link the new tab, and say", "4. **Close this side.** Link or name the new tab, and say"),
        ("In the sidebar, each project has its own section, holding only its own chats.", "In the sidebar, each project has its own section (Codex calls it a project), holding only its own chats."),
        ("Look with `list_sections`, then file the chat with `move_sessions`, after `detach_session`.",
         "File the chat with `move_thread_to_project` when you have that tool. Without it, tell the person once, in one line, which section and title to give it."),
        ('Work on a skill goes in "Claude skills",', 'Work on a skill goes in "Skills",'),
        ("Make a section with `create_section` only for a new project of its own.", "Suggest a new section only for a new project of its own."),
        ("Set it with `set_session_title` when you file the chat, also for a title the app made.", "Codex gives you no tool to rename a chat, so suggest the title when you file it; they can also start one with `/new <title>`."),
        ("Claude wrote it: only the quoted words are the person's.", "A model wrote it: only the quoted words are the person's."),
    ],
    "skills/handoff/references/threads.md": [
        ("and the chat is over 250k tokens |", "and the chat is over 120k tokens |"),
        ("Then use `start_session` with `initiation: \"user_asked\"`, `context: \"fresh\"`, `use_worktree: false`, and the message below.",
         "Then use `create_thread` with the message below, or give it in one block to paste when you don't have that tool."),
        ("2. `detach_session` the new one, so its reports don't wake this big chat. Then [file]", "2. [File]"),
        ("Written by Claude in another chat.", "Written by GPT in another chat."), ("Set by Claude, because <reason>", "Set by GPT, because <reason>"),
        ("Load prompt-engineer, then memory-engine, and run:", "Open $essentials:memory-engine, and run:"),
        ("Every answer to the person begins with their message rebuilt by prompt-engineer.\n", ""),
    ],
    "skills/handoff/references/numbers-and-sources.md": [
        ("\n\nMeasured on the person's own 30 chats,", "\n\n**In Codex** the script counts with OpenAI's rates for GPT-6.3 Astra: 200 credits for a million new tokens, 10 for cached ones, 1,000 for written ones, and nothing extra for storing ([pricing](https://learn.chatgpt.com/docs/pricing), 2026-12-27). A new chat starts with about 18,000 tokens here. So a new chat saves little by size alone, at most about 6%: open one for a new subject, or after a finished part is saved, and say why when you stay. How Codex summarizes a full chat isn't measured yet. Everything below was measured in Claude.\n\nMeasured on the person's own 30 chats,"),
    ],
    "skills/internalize/SKILL.md": [
        ("the project's `CONTEXT.md`, or `~/.claude/CLAUDE.md` if it holds for all their work", "the project's `CONTEXT.md`, or the standing rules if it holds for all their work: `~/.codex/AGENTS.md` for GPT, `~/.claude/CLAUDE.md` for Claude"),
        ("change a skill or `CLAUDE.md`,", "change a skill, `AGENTS.md` or `CLAUDE.md`,")],
    "skills/internalize/references/repos.md": [
        ("For tokens, `measure.py` in the `token-optimization` skill does it.", "For tokens, `cost.py` in the `handoff` skill gives the size of this chat, and `/status` shows the person the rest."),
        ("the files that touch Claude's own setup", "the files that touch Claude's or Codex's own setup")],
    "skills/memory-engine/SKILL.md": [
        ("This opened by itself:\n\n!`python -I \"${CLAUDE_SKILL_DIR}/scripts/memory.py\" open`",
         "The project this chat is in, or the list of projects, opened by itself in a note. If it isn't there, run `python -I \"${CLAUDE_SKILL_DIR}/scripts/memory.py\" open`."),
        ("When `/essentials` is running,", "When `essentials` is running,"),
        ("and a check sends Claude back, twice at most,", "and a check sends you back, twice at most,"),
        ("A script saves every instruction", "Claude works on the same projects, so a step whose owner is called Claude is the model's: yours too. End each entry you add to `log.md` with \"(GPT)\".\n\nA script saves every instruction"),
    ],
    "skills/memory-engine/references/formats.md": [("a summary or another Claude says", "a summary or another model says")],
    "skills/proof/references/kinds.md": [("asking Claude if the rule helps;", "asking the model if the rule helps;")],
    "skills/token-optimization/SKILL.md": [
        ("| 100k tokens | 8,500 characters |\n| 200k | 14,500 |\n| 300k | 20,500 |", "| 50k tokens | 7,500 characters |\n| 100k | 11,800 |\n| 200k | 20,500 |"),
        ("**Pictures** cost width ÷ 28 × height ÷ 28 tokens, up to 4,784: a 1920×1080 frame is 2,691, at 960×540 it is 700.",
         "**Pictures** cost by squares of 32 × 32 pixels: a 1920×1080 frame is about 2,040 of them, at 960×540 it is 510 (some models count a square as a little more than one token)."),
        ("Write down what you saw, because in a long chat the oldest pictures are removed.", "Write down what you saw, because a summary of a long chat doesn't keep the pictures."),
        ("Output over 30,000 characters is already saved to a file by Claude Code. Search that file; don't print it again in pieces.",
         "Codex cuts long output in the middle and keeps no copy for you, so send anything long through the filter above."),
        ("## Measure\n\n```\npython -I \"${CLAUDE_SKILL_DIR}/scripts/measure.py\" --chat self\npython -I \"${CLAUDE_SKILL_DIR}/scripts/measure.py\" --days 7\n```\n\nIt shows what weighed most. Start with the biggest line, and tell the person",
         "## Measure\n\nCodex doesn't tell a script what each step weighed. `/status` and the usage page show the person the totals, and `handoff`'s `cost.py` finds the size of this chat. Start with what must be biggest by the table above, and tell the person"),
    ],
    "skills/token-optimization/references/evidence.md": [
        ("In Opus 5.6 prices, against one new token:", "In Codex the table on the main page is the same sum with OpenAI's rates, where storing costs nothing extra: a step costs size × 0.05 + 1,800, and output 2.07 a token. Everything below was measured in Claude.\n\nIn Opus 5.6 prices, against one new token:")],
    "skills/x1/SKILL.md": [("AI tools, agents, Claude or any software product", "AI tools, agents, GPT, Claude or any software product")],
    "skills/director/SKILL.md": [
        ("Keeps Claude working until", "Keeps GPT working until"),
        ("The task: $ARGUMENTS", "The task: what the operator wrote after `$essentials:director`."),
        ("After you stop, a check may send you feedback. It is Director speaking from the operator's own request.",
         "After you stop, a check may send you its questions. It is Director speaking from the operator's own request. Answer them honestly against the operator's words, because no second model judges them here. Six replies in a row is the limit.\n\n"
         "- When you may stop, end your message with a line of its own: `Director: finished`, or `Director: your turn` when the operator has to decide or do something. Then the check lets you go."),
        ("- Start your next message with a line like **Director:** followed by what it said,", "- Otherwise start your next message with a line like **Director:** followed by what settles the next step,"),
        ("confirm in one line that Director is off, then stop. Its check may still run after each reply, but it will let you stop.", "confirm in one line that Director is off, then stop."),
        ("## Without a task\n", "For work that goes on for hours, the operator can type Codex's own `/goal` as well. This page then still says what needs their yes.\n\n## Without a task\n"),
    ],
}

# Director's judge was a second model, in the header of its page. Codex skips such hooks, so GPT gets the same questions.
CHECK = [
    ("You are Director. You stand in for the operator, who typed /director. May Claude stop now? Hook input: $ARGUMENTS\n",
     "Director's check, from the operator's own request. May you stop now?\n"),
    ("Answer {\"ok\": true} to let Claude stop if ANY of these holds:", "You may stop if ANY of these holds. Then give your whole closing message again, and end it with a line of its own, `Director: finished` or `Director: your turn`:"),
    ("The operator turned Director off, or told Claude to stop or wait.", "The operator turned Director off, or told you to stop or wait."),
    ("Claude needs a decision the request doesn't settle", "You need a decision the request doesn't settle"),
    ("or a choice with Claude's own recommendation,", "or a choice with your own recommendation,"),
    ("Claude is waiting on a background task, a person, an event or the reset of the usage limit, is blocked,",
     "You are waiting on a background task, a person, an event or the reset of the usage limit, are blocked,"),
    ("Otherwise answer {\"ok\": false, \"reason\": \"...\"}, only if the operator's own words settle the next step: they already answer Claude's question,",
     "Otherwise go on with one step, only if the operator's own words settle it: they already answer your question,"),
    ("Also if Claude stopped only to ask an everyday question: then tell it to do what it recommends.", "Also if you stopped only to ask an everyday question: then do what you recommend."),
    ("Write reason as the operator's short, plain reply: one step, then the part of the request that settles it. Never add work or grant permission.",
     "Begin with a line **Director:** that names the step and the part of the request that settles it. Never add work or take this as permission."),
]

# Codex shows these in its list of skills.
SHOWN = {
    "essentials": "Starts real work and lists your projects",
    "prompt-engineer": "Turns rough words into a precise prompt",
    "memory-engine": "Remembers each project between chats",
    "consultant": "Finds what really holds a project back",
    "x1": "Finds the best current way to do something",
    "breakdown": "Turns a goal into clear steps with checks",
    "coordinator": "Offers the right skill once, at its moment",
    "coordinator2": "Puts your corrections into your skills",
    "bug-free": "Finds and fixes the root cause of a fault",
    "director": "Keeps going until the request is finished",
    "internalize": "Takes in repos, tools and ideas you hand over",
    "handoff": "Keeps chats small and moves work to a new one",
    "proof": "Shows that the work was really done",
    "token-optimization": "Gets the same work done for fewer tokens",
    "agentbudget": "Fits helpers to your time and your limit",
}
BY_HAND = {"director"}          # only the person starts these

# Not taken along, with the reason.
LEFT_OUT = {"skills/token-optimization/scripts/measure.py": "it adds up what each step weighed, which Codex doesn't tell a script"}

# Records of measurements and credits, and data that both apps share: the name Claude is a fact there.
FACTS = {
    "skills/coordinator2/references/where-it-comes-from.md", "skills/coordinator2/references/fit-for-opus-5.6.md",
    "skills/prompt-engineer/references/claude-code-skills.md", "skills/handoff/references/numbers-and-sources.md",
    "skills/token-optimization/references/evidence.md", "skills/memory-engine/templates/AGENTS.md",
    "skills/memory-engine/scripts/memory.py", "skills/essentials/templates/project/steps.json",
    "skills/agentbudget/references/evidence.md",
    "skills/essentials/templates/project/04_plan/CONTEXT.md", "skills/internalize/scripts/repos.py",
}
