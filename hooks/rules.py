#!/usr/bin/env python3
"""The one place where the pack's rules are kept by a script instead of by memory.

A page or a reminder can be skipped; these moments can't:
- when a chat starts (SessionStart): says when essentials should open.
- before a tool runs (PreToolUse): keeps skills closed that the person left out, stops a skill page being changed by someone
  who hasn't opened the guide of the model that reads it, and work that starts in a big chat or on a handed-over repo without the choice being made.
- just before the closing message (the app's wrap_up tool): says what that message still has to hold, for no extra step.
- before a step that can't be undone: the person's own words for it are there (undo.py).
- before a file changes: it is settled which skill the message needs (route.py).
- after a tool ran (PostToolUse): counts how big the chat is, and says once when a new one costs less (size.py). When a skill
  opened, notes it for this message and gives the checklist of rules the person made for it (workers.py). When an answer was
  posted in a claude.ai project, reads which skills it names.
- before Claude may finish (Stop): looks whether it is there, sends Claude back at most twice, then tells the person.
- after a summary (SessionStart, compact): puts the host, coordinator and token-optimization back.

A rule is kept only while its skill is on in this chat (config.py). Without a choice of the person, every skill is on.
What only judgement can decide is asked at the moment it matters, never guessed here. A fault never stops the work, and the person hears once that a check didn't run.
"""
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config
import route
import size
import user_prompt as up
import workers
from config import CLAUDE_ONLY, CODEX_ONLY, GPT_GUIDES, GUIDES, note_file, skill_enabled

SKILLS = config.SKILLS_DIR
ALWAYS = ("essentials", "memory-engine", "prompt-engineer", "coordinator", "handoff", "internalize", "injector", "token-optimization")
UPDATES = re.compile(r"^\s+updates:\s*(?:each-correction|project-end|never)\s*$", re.M)      # in a skill's header: when coordinator2 may change it
SKILL_PAGE = re.compile(r"[\\/]skills[\\/]+(?!synced)([\w.-]+)[\\/]+(?:SKILL|references[\\/]+[\w./\\-]+)\.md$", re.I)
WRITES = re.compile(r"(?<![0-9&])>>?\s*[\"'~$\w/]|\bsed\s+-i|\btee\b|write_text|Set-Content|Out-File|Add-Content|open\([^)]*[\"'][wa]|\bcp\b|\bmv\b", re.I)
MEMORY = re.compile(r"(?:^|[\\/])(?:CONTEXT|log|requests|commands|lessons)\.md$|steps\.json$|[\\/]threads[\\/]", re.I)
SEEN_WHOLE = 250            # characters: what the desktop app shows whole when Claude goes on working after it
BIG_PLAN, BIG_PROJECT, TRIES = 4, 5, 2
PART_PLAN = 3               # steps: a shorter plan is a small job, which costs less where it is


def page(name):
    text = (SKILLS / name).read_text(encoding="utf-8")
    return re.sub(r"\A---\n.*?\n---\n", "", text.replace("\r\n", "\n"), flags=re.S).strip()


def headings(name):
    found = [ln.strip() for ln in page(name).splitlines() if ln.startswith("#")]
    return found[0], found[-1]


def flat(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(flat(b.get("text") or b.get("content") or "") for b in content if isinstance(b, dict))
    return ""


def scan(path):
    """What holds for this chat, and what happened since the person's last message."""
    names = [p.name for p in up.PROJECTS.iterdir() if p.is_dir() and p.name[0] not in "._"] if up.PROJECTS.is_dir() else []
    c = {"project": "", "filed": False, "me": "self", "guides": set(), "labels": set()}
    fresh = lambda key="start": {"key": key, "sent": 0, "now": 0, "length": 0, "shell": [], "inputs": "", "said": ""}
    turn, waiting = fresh(), {}
    wanted = {g: headings(g) for g in (*GUIDES, *GPT_GUIDES)}
    for r in up.read_early(path, waiting):
        if up.usable(r) and not r.get("isMeta"):
            up.switch(r, c, waiting)
    for r in up.read_tail(path):
        if not up.usable(r):
            continue
        m = r.get("message") or {}
        if r.get("subtype") == "compact_boundary":
            c["guides"].clear()             # what was read is gone, but the turn goes on
            continue
        if r.get("type") == "user":
            text = flat(m.get("content"))
            c["guides"] |= {g for g, (first, last) in wanted.items() if first in text and last in text}
        said = up.their_message(r)
        if said:
            if r.get("type") != "attachment":
                turn = fresh(r.get("timestamp") or "start")
        if r.get("type") == "user":
            for b in up.blocks(m):
                for s in turn["shell"]:
                    if b.get("type") == "tool_result" and s["id"] == b.get("tool_use_id") and not s["later"]:
                        s["end"] = moment(r.get("timestamp"))
        if not said and r.get("type") == "user" and not any(b.get("type") == "tool_result" for b in up.blocks(m)):
            turn["sent"], turn["now"], turn["length"] = turn["sent"] + turn["now"], 0, 0      # Claude had finished; this woke it
        if r.get("isMeta"):
            continue
        up.switch(r, c, waiting)
        if r.get("type") != "assistant":
            continue
        for b in up.blocks(m):
            if b.get("type") == "text" and isinstance(b.get("text"), str):
                turn["now"] += up.prompts_in(b["text"])
                turn["length"] += len(b["text"])
                turn["said"] += b["text"] + "\n"
            elif b.get("type") == "tool_use":
                name, given = str(b.get("name")), b.get("input") if isinstance(b.get("input"), dict) else {}
                turn["sent"] += turn["now"] if turn["length"] <= SEEN_WHOLE or not config.desktop() else 0
                turn["now"], turn["length"] = 0, 0
                whole = json.dumps(given, ensure_ascii=False)
                turn["inputs"] += whole
                if name in ("Bash", "PowerShell"):
                    command = str(given.get("command", ""))
                    turn["shell"].append({"text": command, "id": b.get("id"), "start": moment(r.get("timestamp")), "end": None, "later": bool(given.get("run_in_background"))})
                    c["project"] = up.project_in(command, names) or c["project"]
    return c, turn


def owed(c, turn, sid, last=""):
    """Every rule that should have been kept by now and wasn't: (short name, what to do)."""
    out = []
    if c["project"] and skill_enabled(sid, "memory-engine"):
        up.flush(sid, c["project"])
        ids = up.unsorted(c["project"], sid)
        if ids:
            out.append(("logged command", f"{', '.join(ids)} in {c['project']}/commands.md came from the person and isn't sorted. For each: log every wish in it with "
                        f"memory-engine's `request`, then `sort {c['project']} ID \"r1 r2\"`, or `sort {c['project']} ID none \"why\"` when it asks for nothing."))
    if c["project"] and skill_enabled(sid, "coordinator2"):
        done = finished(c["project"], turn)
        if done and "coordinator2" not in turn["said"] + turn["inputs"] and not (up.SEEN / f"{sid}-review-{c['project']}-{done}").exists():
            out.append(("review at the end", f"{c['project']} is finished. Offer coordinator2 now, which puts what the person had to correct into the skills."))
    if skill_enabled(sid, "prompt-engineer") and not c["guides"] >= set(GUIDES) and shell_changed(turn):
        out.append(("skill text", f"{', '.join(shell_changed(turn))} was changed without its guides. {how_to_open()} Hold the new text against both and repair it."))
    return out


def finished(project, turn):
    folder = up.PROJECTS / project
    try:
        if "status: finished" in turn["inputs"] and re.search(r"^status: finished", (folder / "CONTEXT.md").read_text(encoding="utf-8"), re.M):
            return "finished"
        steps = json.loads((folder / "steps.json").read_text(encoding="utf-8"))
        steps = steps.get("steps", []) if isinstance(steps, dict) else steps
        if "steps.json" in turn["inputs"] and len(steps) >= BIG_PROJECT and all(s.get("done") for s in steps) and since(turn, folder / "steps.json"):
            return str(len(steps))
    except (OSError, ValueError, AttributeError):
        pass
    return ""


def moment(stamp):
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def since(turn, path):
    start = moment(turn["key"])
    try:
        return start is not None and path.stat().st_mtime >= start
    except OSError:
        return False


def during(command, path):
    """Whether the file was last written while this command ran. Other chats change skills too, and that isn't this one's doing."""
    try:
        return command["start"] is not None and command["start"] - 1 <= path.stat().st_mtime <= (command["end"] or float("inf")) + 1
    except OSError:
        return False


def shell_changed(turn):
    """Skill pages that a shell command of this turn wrote to. A command that only reads one doesn't count."""
    commands = [{**s, "text": s["text"].replace("\\", "/")} for s in turn["shell"] if WRITES.search(s["text"]) and "skills/" in s["text"].replace("\\", "/")]
    if not commands:
        return []
    return [f"{p.parts[-2]}/{p.name}" for p in (up.HOME / "skills").glob("*/**/*.md")
            if SKILL_PAGE.search(str(p)) and any(p.relative_to(up.HOME / "skills").parts[0] in s["text"] and p.name in s["text"] and during(s, p) for s in commands)]


def how_to_open(which="both"):
    return f'Open {"it" if which == "gpt" else "them"} in one step: {config.python()} -I "{(SKILLS / "coordinator2/scripts/guide.py").as_posix()}" {which}'


def readers(path, text=""):
    """Whose model reads this page as its instructions: "claude", "gpt", both or neither. Where the file lies says it."""
    spot = Path(path)
    where, name = path.replace("\\", "/"), spot.name
    if "backup" in where:
        return set()
    if name in ("AGENTS.md", "AGENTS.override.md"):                                     # Codex reads it; Claude too, where a CLAUDE.md beside it points to it
        beside = spot.with_name("CLAUDE.md")
        return {"gpt", "claude"} if beside.is_file() and "@AGENTS.md" in beside.read_text(encoding="utf-8", errors="ignore") else {"gpt"}
    if name == "CLAUDE.md":
        return set() if text.strip() == "@AGENTS.md" else {"claude"}
    if re.search(r"(?:^|/)\.agents/skills/.+\.md$|(?:^|/)\.codex/(?:skills/.+\.md|agents/.+\.toml)$", where) or name.startswith("for-gpt"):
        return {"gpt"}
    return {"claude"} if SKILL_PAGE.search(path) or re.search(r"(?:^|/)\.claude/(?:agents|commands|rules)/.+\.md$", where) else set()


def misplaced(path, text, who):
    """What this text uses that a model reading this page doesn't have. The guides themselves name both sides."""
    if re.search(r"[\\/](?:prompt-engineer|coordinator2)[\\/]+references[\\/]", path):
        return []
    return [m.group() for reader, only in (("gpt", CLAUDE_ONLY), ("claude", CODEX_ONLY)) if reader in who for m in only.finditer(text)]


def say(event, **more):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **more}}))


def deny(reason):
    say("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


def pages(sid, again=False):
    """The pages of coordinator and token-optimization, each once, and only while its skill is on. again: a summary removed them."""
    names = [s for s in config.OPENED_BY_SCRIPT if skill_enabled(sid, s) and (up.first_time(f"{sid}-{s}") or again)]
    lists = [t for s in names if (t := workers.opened(sid, s))]
    texts = [page(f"{s}/SKILL.md").replace("](references/", f"]({(SKILLS / s / 'references').as_posix()}/").replace("](../", f"]({SKILLS.as_posix()}/").replace("The request: $ARGUMENTS\n\n", "")
             .replace("${CLAUDE_SKILL_DIR}", (SKILLS / s).as_posix()) for s in names]
    return "\n\n".join([f"Already open, so don't load again: {' and '.join(names)}.", *texts, *lists]) if names else ""


def chat_starts(e, sid):
    """When to open essentials, and the host's voice. After a summary: what the person chose, and the pages that go with it."""
    state = config.session_state(sid)
    if e.get("source") == "compact":
        size.summarized(sid)
    if state["skipped"]:
        return
    if state["skill_mode"] in config.ACTIVE and e.get("source") == "compact":
        return say("SessionStart", additionalContext="\n\n".join([*start_pack(sid, again=True), *other_name()]))
    out = [json.loads((HERE / "wake.json").read_text(encoding="utf-8"))["hookSpecificOutput"]["additionalContext"]]
    if state["skill_mode"] == "pending":
        out.append(config.choice_note(sid))
    elif state["host"] and up.first_time(f"{sid}-host-{state['host']}"):
        out.append(config.host_page(state["host"])[0])
    out += other_name()
    say("SessionStart", additionalContext="\n\n".join(out))


def other_name():
    return [] if config.python() == "python" else ["On this computer Python is called python3. Where a page of the pack says `python -I`, run `python3 -I`."]


def memory_opens(e):
    """What the projects folder holds, given when memory-engine opens. The page can't run it itself: where Python has another name, the whole skill would fail to load."""
    try:
        return subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(SKILLS / "memory-engine/scripts/memory.py"), "open"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=15, cwd=e.get("cwd") if Path(str(e.get("cwd"))).is_dir() else None).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        config.log_error("rules.py: memory open")
        return ""


def start_pack(sid, again=False):
    """What Claude needs right after the person chose, as separate notes: what is on, what to open, what was handed over."""
    state, out = config.session_state(sid), [config.mode_note(sid)]
    load = [s for s in config.OPENED_BY_CLAUDE if skill_enabled(sid, s)]
    if load and not again:
        out.append(f"Load now with the Skill tool, unless already open: {', '.join(load)}.")
    handed = note_file(sid).get("handed")
    if handed and skill_enabled(sid, "internalize"):
        note_file(sid, handed="")
        out.append(handed)
    if not again and state["skill_mode"] == "custom" and not skill_enabled(sid, "coordinator"):
        out.append("They left coordinator out, so don't offer other skills in this chat.")
    if state["host"] and (up.first_time(f"{sid}-host-{state['host']}") or again):
        out += [config.host_page(state["host"])[0]] + ["The first words were already said in this chat."] * again
    if route.on(sid) and not again and not note_file(sid).get("skills"):
        out.append(route.question(sid))
    return [*out, *filter(None, [pages(sid, again)])]


def open_essentials(sid):
    """Essentials opens: the question comes first, unless it was answered in this chat before."""
    state = config.session_state(sid)
    if state["skill_mode"] in config.ACTIVE:
        return "\n\n".join(["The settings are known, so don't ask about them now. " + config.mode_note(sid), *filter(None, [pages(sid)])])
    note_file(sid, skill_mode="pending", skipped=False)
    return config.choice_note(sid)


def closed(skill, sid):
    """Why this skill of the pack stays closed for now; empty when it may open."""
    state = config.session_state(sid)
    if skill == "essentials":
        return "The person chose to go without essentials in this chat. Do what they asked. They can type /essentials to bring it back." if state["skipped"] else ""
    if skill not in config.SKILLS or state["skill_mode"] in (None, "auto") or skill_enabled(sid, skill):
        return ""
    if state["skill_mode"] == "pending":
        return config.choice_note(sid)
    return (f"{skill} is off in this chat: the person chose which skills are on. If they just asked for it or said yes to it, add it with this and load it then: "
            f"{config.command(sid, 'custom ' + ' '.join([*state['enabled_skills'], skill]))}. Otherwise go on without it.")


def guides_in(text):
    return {g for g in (*GUIDES, *GPT_GUIDES) for first, last in [headings(g)] if first in text and last in text}


def open_guides(e, sid):
    """Which guides Claude has read here: from the chat's record, or without one from what after_tool saw go by."""
    if Path(str(e.get("transcript_path"))).is_file():
        return scan(e["transcript_path"])[0]["guides"]
    return set(note_file(sid).get("guides") or [])


ASK_UPDATES = ("Unless the person already said it, ask them now, with AskUserQuestion: when they correct something this skill did, should the skill be updated right away (recommended), "
               "at the end of a project, or never by itself? Then put `updates: each-correction`, `project-end` or `never` under `metadata:` in its header.")


def before_tool(e, sid):
    name, given = str(e.get("tool_name")), e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    skill = str(given.get("skill", "")).split(":")[-1] if name == "Skill" else ""
    if skill:
        reason = closed(skill, sid) or route.before_no_return(sid, name, given)       # director waits for a yes in every mode, also when the pack is off
        if reason:
            return deny(reason)
        if skill == "essentials":
            return say("PreToolUse", additionalContext=open_essentials(sid))
    if config.session_state(sid)["skill_mode"] not in config.ACTIVE:
        return
    reason, told = not skill and route.before_no_return(sid, name, given) or route.before_verdict(sid, name, given, False), ""
    if not reason and route.changes(name, given):
        if route.undecided(sid) and Path(str(e.get("transcript_path"))).is_file():
            route.heard(sid, scan(e["transcript_path"])[1]["said"])
        reason, told = route.before_change(sid, name, given)
    if reason:
        return deny(reason)
    if told:
        print(json.dumps({"systemMessage": told}))
        return
    if name in ("Bash", "PowerShell") or name.startswith("mcp__") and not re.search(r"__(?:wrap_up|update_plan)$", name):      # only here for the checks above
        return
    if name.endswith("wrap_up") and Path(str(e.get("transcript_path"))).is_file():
        c, turn = scan(e.get("transcript_path"))
        route.heard(sid, turn["said"])
        todo = [*route.owed(sid), *owed(c, turn, sid)]
        out = ["Before you finish, a check will look for this:\n- " + "\n- ".join(t for _, t in todo)] if todo else []
        told = up.news(sid, c["project"], turn["inputs"]) if c["project"] and skill_enabled(sid, "memory-engine") else ""
        if out or told:
            say("PreToolUse", additionalContext="\n\n".join([*out, *([told] if told else [])]))
        return
    if name.endswith("update_plan"):
        if new_part(e, sid, plan=[str(i.get("content")) for i in given.get("items") or [] if isinstance(i, dict)]):
            return
        if len(given.get("items") or []) >= BIG_PLAN and skill_enabled(sid, "coordinator") and note_file(sid).get("plan") is False:
            note_file(sid, plan=True)
            say("PreToolUse", additionalContext="Keep a simple job simple. Tell the person in your next words, a line each: what was already done, and what in this plan "
                                                "is more than they asked for, with the reason. Without a good reason, drop it.")
        return
    if skill in ("internalize", "injector"):       # injector studies the repos by internalize's own page
        note_file(sid, repos="")
    elif skill in config.OPENED_BY_SCRIPT:
        up.first_time(f"{sid}-{skill}")
    if skill in ALWAYS:
        return
    path = str(given.get("file_path") or given.get("notebook_path") or "")
    now = note_file(sid)
    repos = now.get("repos") if skill_enabled(sid, "internalize") else ""
    text = str(given.get("content") or given.get("new_string") or "")
    who = readers(path, text)
    if who and (repos or skill_enabled(sid, "prompt-engineer")):
        if repos and SKILL_PAGE.search(path):
            return deny(f"A repo was handed over ({repos}) and internalize isn't open. Whatever goes from a repo into a skill goes through internalize: load it, then go on.")
        missing = {"claude": GUIDES, "gpt": GPT_GUIDES}
        missing = [r for r in sorted(who) if not set(missing[r]) <= open_guides(e, sid)]
        if missing:
            whose = " and ".join({"claude": "Claude", "gpt": "GPT"}[r] for r in missing)
            return deny(f"This page is read by {whose}, and the guide for writing to {whose} isn't open in this chat, or a summary removed it. "
                        f"{how_to_open('all' if len(missing) > 1 else 'gpt' if missing == ['gpt'] else 'both')} "
                        "Then write it by them. Only change a skill when the person ordered this change, said yes to it, corrected something this skill led to, or its own text leads to a big, clear mistake (coordinator, section 5); otherwise fix the work and log a `request`.")
        wrong = misplaced(path, text, who)
        if wrong:
            return deny(f"{', '.join(dict.fromkeys(wrong))}: {'one of the models that read' if len(who) > 1 else 'the model that reads'} this page doesn't have that. "
                        "Use its counterpart from the table in prompt-engineer/references/for-gpt.md. If there is none, leave it out here and keep it in the other app's own version.")
    new = SKILL_PAGE.search(path)
    if (new and name == "Write" and path.lower().endswith("skill.md") and "backup" not in path and skill_enabled(sid, "coordinator2") and not Path(path).exists()
            and not UPDATES.search(str(given.get("content") or "")) and up.first_time(f"{sid}-updates-{new.group(1)}")):
        return deny("This new skill doesn't say when it may be updated. " + ASK_UPDATES)
    if MEMORY.search(path):
        return
    if path and name in ("Edit", "Write", "NotebookEdit"):
        other = who_has(path, sid)
        if other and skill_enabled(sid, "coordinator"):
            return deny(f"Another chat (record {other[0][:8]}) changed this file {other[1]} minutes ago and may still be on it. See what it is doing: the project's now.md, or ListAgents. "
                        "If it has this change already, leave it there and say so. If yours is a different change, read the file again and run this call once more.")
    if repos and not now.get("repos_asked"):
        note_file(sid, repos_asked=True)
        return deny(f"A repo was handed over ({repos}) and internalize isn't open. If any of it is going to be used, kept or built in, load internalize first. "
                    "If it was only a question or a link to look at, run this call again.")
    if new_part(e, sid, opens=name in ("Skill", "Agent")):
        return
    if skill == "skill-creator" and skill_enabled(sid, "coordinator2"):
        say("PreToolUse", additionalContext="If this makes a new skill, one question comes before the draft. " + ASK_UPDATES)


def new_part(e, sid, plan=None, opens=False):
    """In a big chat: stops once where a new part begins, unless the person chose to stay. A part begins with a plan of some length, a skill or a helper,
    or an edit after a message of some length. Short plans, and edits after an "ok", go on with the part that is running."""
    now = note_file(sid)
    if not now.get("open") or now.get("asked") or not skill_enabled(sid, "handoff") or config.new_work(sid) == "stay":
        return False
    if plan and re.search(r"\bnew (?:chat|tab)", " ".join(plan), re.I):       # Claude is opening it already
        note_file(sid, asked=True)
        return False
    if not (len(plan) >= PART_PLAN if plan is not None else opens or now.get("long")):
        return False
    note_file(sid, asked=True)
    deny(f"This chat is at {now['open']}, where a new part costs less in a new chat. Decide now. If you are finishing or correcting the same part, run this call again. "
         f"If the person's last message starts something new, or you said the next part gets a new chat, do this before anything else: {config.before_new_work(sid, not config.new_work(sid) and was_asked(e))}.")
    return True


def was_asked(e):
    if not Path(str(e.get("transcript_path"))).is_file():
        return False
    return any(b.get("type") == "tool_use" and up.asks_new_work(b.get("name"), b.get("input"))
               for r in up.read_tail(e.get("transcript_path")) if up.usable(r) and r.get("type") == "assistant" for b in up.blocks(r.get("message") or {}))


def who_has(path, sid):
    """The other chat that changed this file in the last hour, told once. Otherwise the file is marked as this chat's."""
    book, now, key = up.SEEN / "who-has.json", time.time(), str(path).replace("\\", "/").casefold()
    try:
        files = {k: v for k, v in json.loads(book.read_text(encoding="utf-8")).items() if now - v[1] < 3600}
    except (OSError, ValueError):
        files = {}
    had = files.get(key)
    if had and had[0] != sid and up.first_time(f"{sid}-who-{int(had[1])}"):
        return had[0], max(1, round((now - had[1]) / 60))
    files[key] = [sid, now]
    up.SEEN.mkdir(parents=True, exist_ok=True)
    book.write_text(json.dumps(files), encoding="utf-8")
    return None


POSTS = re.compile(r"hearthbot__(?:post|edit)_message$")
SHOWS = re.compile(r"__(?:publish_files|publish_version|create_from_type|deploy_website)$")
TO_JUDGE = re.compile(r"\.(?:png|jpe?g|gif|webp|svg|mp4|mov|webm|mp3|wav|pdf|html?|pptx|docx|md)$", re.I)      # what a person looks at, hears or reads


def answered(name, given, sid):
    """An answer or a page went to the person: which skills it names, and whether it shows something that cobra judges."""
    if POSTS.search(name):
        route.heard(sid, str(given.get("text", "")))
    given_out = [a for a in given.get("attached_outputs") or [] if isinstance(a, dict)]
    files = [str(a["ref"]) for a in given_out if a.get("kind") == "file" and TO_JUDGE.search(str(a.get("ref", "")))]
    pages = [str(a.get("title") or a.get("ref", "")) for a in given_out if a.get("kind") == "frame"]
    pages += [str(given.get("title") or "a page")] if SHOWS.search(name) else []
    if files or pages:
        route.shown(sid, files, pages)


def page_read(given):
    """The skill whose page this call read, for when the Skill tool can't open it."""
    found = re.search(r"/skills/([\w-]+)/SKILL\.md", str(given.get("file_path") or given.get("command") or "").replace("\\", "/"))
    return found[1] if found and found[1] in config.SKILLS and found[1] not in workers.APART else ""


def after_tool(e, sid):
    """Counts the chat, and speaks at two moments: the size where a new chat costs less, and a skill that just opened."""
    size.add(sid, e.get("tool_input"), e.get("tool_response"))
    if config.session_state(sid)["skill_mode"] not in config.ACTIVE:
        return
    out, name, given = [], str(e.get("tool_name")), e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    if config.in_project() and not note_file(sid).get("message"):       # a new thread gets its first message before the pack has arrived
        out.append(route.new_message(sid, "", project=True, passed_on=True))
    answered(name, given, sid)
    if POSTS.search(name):
        out.append(route.posted(sid))
    if name in ("Bash", "PowerShell") and "proof.py" in str(given.get("command", "")) and re.search(r"\b[\w-]+: passes\b", json.dumps(e.get("tool_response"), ensure_ascii=False, default=str)):
        note_file(sid, proved=(note_file(sid).get("proved") or 0) + 1)      # director's limit counts from the last real progress
    if not Path(str(e.get("transcript_path"))).is_file():
        read = guides_in(json.dumps(e.get("tool_response"), ensure_ascii=False))
        if read:
            note_file(sid, guides=sorted({*(note_file(sid).get("guides") or []), *read}))
    if name in ("Read", "Bash", "PowerShell") and page_read(given):
        route.loaded(sid, page_read(given))
    if name == "Skill":
        name = str(given.get("skill", "")).split(":")[-1]
        route.loaded(sid, name)
        if name not in workers.APART:
            out.append(workers.opened(sid, name))
        if name == "memory-engine":
            out.append(memory_opens(e))
        if name in ("consultant", "breakdown") and skill_enabled(sid, "director") and not note_file(sid).get("offered"):
            note_file(sid, offered=True)
            out.append("Is this a job with many steps that can go on without their eyes? Then offer director in one line of your answer: what it would finish, and what it would still ask. Their yes starts it.")
    out.append(size.alert(sid, e.get("transcript_path")))
    if any(out):
        say("PostToolUse", additionalContext="\n\n".join(filter(None, out)))


def stop(e, sid):
    if config.session_state(sid)["skill_mode"] not in config.ACTIVE:
        return
    said = str(e.get("last_assistant_message") or "")
    size.add(sid, said)
    route.heard(sid, said)
    todo, key = [], f"m{note_file(sid).get('message') or 0}"
    try:
        c, turn = scan(e.get("transcript_path"))
    except (OSError, TypeError):            # a cloud project keeps no record on disk; what the other hooks noted is still there
        config.log_error("rules.py: no record")
    else:
        key = turn["key"]
        route.heard(sid, turn["said"] + said)
        if c["project"] and skill_enabled(sid, "memory-engine"):
            up.news(sid, c["project"], turn["inputs"], quiet=True)
        todo += owed(c, turn, sid, said)
    todo += route.owed(sid)
    now = note_file(sid)
    if now.get("message") and not now.get("greeted"):
        how = "Edit that answer; don't post it again. It" if now.get("project") else "Your first answer"
        todo.append(("settings line", f'{how} has to open with this line, word for word: "{config.settings_line(sid)}"'))
    if not todo:
        note_file(sid, finished=True)
        return
    close = "correct the answer you posted with an edit, and post only what is new" if now.get("project") else "close with your whole answer again"
    if any(up.first_time(f"{sid}-stop-{key}-{i}") for i in range(TRIES)):
        return print(json.dumps({"decision": "block", "reason": f"Not finished yet. Do this, then {close}:\n- " + "\n- ".join(t for _, t in todo)}))
    note_file(sid, finished=True)
    if up.first_time(f"{sid}-stop-{key}-told"):
        print(json.dumps({"systemMessage": "Claude was sent back twice and still skipped: " + ", ".join(n for n, _ in todo) + "."}))


def main():
    given = sys.stdin.buffer.read().decode("utf-8")
    if not given.strip():           # hooks.json starts it with python and python3; the second one finds nothing left to read
        return
    e = json.loads(given)
    sid = e.get("session_id", "")
    if not isinstance(sid, str) or not re.fullmatch(r"[\w-]+", sid):
        return
    kind = e.get("hook_event_name")
    if e.get("agent_id"):       # a helper keeps no rules of the chat, but it can't do what can't be undone either
        given = e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
        reason = kind == "PreToolUse" and config.session_state(sid)["skill_mode"] in config.ACTIVE and (route.before_no_return(sid, str(e.get("tool_name")), given) or route.before_verdict(sid, str(e.get("tool_name")), given, True))
        return deny(reason) if reason else None
    config.begin(sid, e.get("cwd"))
    if kind == "PreToolUse":
        before_tool(e, sid)
    elif kind == "PostToolUse":
        after_tool(e, sid)
    elif kind == "Stop":
        stop(e, sid)
    elif kind == "SessionStart":
        chat_starts(e, sid)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        config.broke("rules.py")
