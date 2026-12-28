#!/usr/bin/env python3
"""The one place where the pack's rules are kept by a script instead of by memory.

A page or a reminder can be skipped; these moments can't:
- before a tool runs (PreToolUse): stops a skill page being changed by someone who hasn't opened the two guides, and work
  that starts in a big chat or on a handed-over repo without the choice being made. Opens coordinator by itself.
- just before the closing message (the app's wrap_up tool): says what that message still has to hold, for no extra step.
- before Claude may finish (Stop): looks whether it is there, sends Claude back at most twice, then tells the person.
- after a summary (SessionStart, compact): puts coordinator back.

What only judgement can decide is asked at the moment it matters, never guessed here. Any problem ends in silence.
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import user_prompt as up

SKILLS = HERE.parent / "skills"
GUIDES = ("prompt-engineer/references/claude-code-skills.md", "coordinator2/references/fit-for-opus-5.6.md")
ALWAYS = ("essentials", "memory-engine", "prompt-engineer", "coordinator", "handoff", "internalize", "token-optimization")
SKILL_PAGE = re.compile(r"[\\/]skills[\\/]+(?!synced)([\w.-]+)[\\/]+(?:SKILL|references[\\/]+[\w./\\-]+)\.md$", re.I)
WRITES = re.compile(r"(?<![0-9&])>>?\s*[\"'~$\w/]|\bsed\s+-i|\btee\b|write_text|Set-Content|Out-File|Add-Content|open\([^)]*[\"'][wa]|\bcp\b|\bmv\b", re.I)
MEMORY = re.compile(r"(?:^|[\\/])(?:CONTEXT|log|requests|commands|lessons)\.md$|steps\.json$|[\\/]threads[\\/]", re.I)
SEEN_WHOLE = 250            # characters: what the app shows whole when Claude goes on working after it
BIG_PLAN, BIG_PROJECT, TRIES = 4, 5, 2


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
    c = {"rebuild": False, "stopped": False, "project": "", "filed": False, "me": "self", "guides": set(), "labels": set()}
    fresh = lambda key="start": {"key": key, "asked": [], "sent": 0, "now": 0, "length": 0, "shell": [], "inputs": "", "said": ""}
    turn, waiting = fresh(), {}
    wanted = {g: headings(g) for g in GUIDES}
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
            own = said.split("\n", 1)[0].strip() not in c["labels"]     # a button's words are Claude's
            if r.get("type") != "attachment":
                turn = fresh(r.get("timestamp") or "start")
            if own and up.needs_prompt(said):
                turn["asked"].append(said)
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
                turn["sent"] += turn["now"] if turn["length"] <= SEEN_WHOLE else 0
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
    shown = turn["sent"] + max(turn["now"], up.prompts_in(last))
    if c["rebuild"] and len(turn["asked"]) > shown:
        starts = "; ".join('"' + " ".join(up.own_words(t).split()[:7]) + '..."' for t in turn["asked"])
        out.append(("rebuilt prompt", f"{len(turn['asked']) - shown} of {len(turn['asked'])} messages have no rebuilt prompt where it arrives whole: {starts}. "
                    "Open the closing message with them, one code block for each, by the prompt-engineer skill, then the answer."))
    if c["project"]:
        up.flush(sid, c["project"])
        ids = up.unsorted(c["project"], sid)
        if ids:
            out.append(("logged command", f"{', '.join(ids)} in {c['project']}/commands.md came from the person and isn't sorted. For each: log every wish in it with "
                        f"memory-engine's `request`, then `sort {c['project']} ID \"r1 r2\"`, or `sort {c['project']} ID none \"why\"` when it asks for nothing."))
        done = finished(c["project"], turn)
        if done and "coordinator2" not in turn["said"] + turn["inputs"] and not (up.SEEN / f"{sid}-review-{c['project']}-{done}").exists():
            out.append(("review at the end", f"{c['project']} is finished. Offer coordinator2 now, which puts what the person had to correct into the skills."))
    if len(c["guides"]) < 2 and shell_changed(turn):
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


def how_to_open():
    return f'Open both in one step: python -I "{(SKILLS / "coordinator2/scripts/guide.py").as_posix()}" both'


def say(event, **more):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **more}}))


def deny(reason):
    say("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


def coordinator(sid, again=False):
    if not again and not up.first_time(f"{sid}-coordinator"):
        return ""
    linked = lambda name: page(f"{name}/SKILL.md").replace("](references/", f"]({(SKILLS / name / 'references').as_posix()}/")
    cheap = linked("token-optimization").replace("The request: $ARGUMENTS\n\n", "").replace("${CLAUDE_SKILL_DIR}", (SKILLS / "token-optimization").as_posix())
    return "coordinator and token-optimization are always on; a script opened their pages, so don't load them again.\n\n" + linked("coordinator") + "\n\n" + cheap


def before_tool(e, sid):
    name, given = str(e.get("tool_name")), e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    if name.endswith("wrap_up"):
        c, turn = scan(e.get("transcript_path"))
        todo = owed(c, turn, sid)
        out = ["Before you finish, a check will look for this:\n- " + "\n- ".join(t for _, t in todo)] if todo else []
        told = up.news(sid, c["project"], turn["inputs"]) if c["project"] else ""
        if out or told:
            say("PreToolUse", additionalContext="\n\n".join([*out, *([told] if told else [])]))
        return
    if name.endswith("update_plan"):
        if len(given.get("items") or []) >= BIG_PLAN and up.note_file(sid).get("plan") is False:
            up.note_file(sid, plan=True)
            say("PreToolUse", additionalContext="Keep a simple job simple. Tell the person in your next words, a line each: what was already done, and what in this plan "
                                                "is more than they asked for, with the reason. Without a good reason, drop it.")
        return
    skill = str(given.get("skill", "")).split(":")[-1] if name == "Skill" else ""
    if skill:
        if skill == "internalize":
            up.note_file(sid, repos="")
        elif skill == "coordinator":
            up.first_time(f"{sid}-coordinator")
        elif skill in ("essentials", "memory-engine"):
            text = coordinator(sid)
            if text:
                say("PreToolUse", additionalContext=text + ("" if skill == "essentials" else "\n\nThis is real work, so load prompt-engineer too: "
                                                            "every message of theirs longer than a sentence is rebuilt."))
        if skill in ALWAYS:
            return
    path = str(given.get("file_path") or given.get("notebook_path") or "")
    now = up.note_file(sid)
    if SKILL_PAGE.search(path) and "backup" not in path:
        if now.get("repos"):
            return deny(f"A repo was handed over ({now['repos']}) and internalize isn't open. Whatever goes from a repo into a skill goes through internalize: load it, then go on.")
        c, _ = scan(e.get("transcript_path"))
        if len(c["guides"]) < 2:
            return deny(f"This changes a skill, and its two guides aren't open in this chat, or a summary removed them. {how_to_open()} "
                        "Then write it by them. Only change a skill when the person ordered this change or said yes to it; otherwise fix the work and log a `request`.")
    if MEMORY.search(path):
        return
    if path and name in ("Edit", "Write", "NotebookEdit"):
        other = who_has(path, sid)
        if other:
            return deny(f"Another chat (record {other[0][:8]}) changed this file {other[1]} minutes ago and may still be on it. See what it is doing: the project's now.md, or ListAgents. "
                        "If it has this change already, leave it there and say so. If yours is a different change, read the file again and run this call once more.")
    if now.get("repos") and not now.get("repos_asked"):
        up.note_file(sid, repos_asked=True)
        return deny(f"A repo was handed over ({now['repos']}) and internalize isn't open. If any of it is going to be used, kept or built in, load internalize first. "
                    "If it was only a question or a link to look at, run this call again.")
    if now.get("open") and not now.get("asked"):
        up.note_file(sid, asked=True)
        return deny(f"This chat is at {now['open']}, where a new part costs less in a new chat. Decide now. If the person's last message starts something new, or you said the next part gets "
                    "a new chat: load the handoff skill and open it before anything else. If you are finishing or correcting the same part, run this call again.")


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


def stop(e, sid):
    c, turn = scan(e.get("transcript_path"))
    if c["project"]:
        up.news(sid, c["project"], turn["inputs"], quiet=True)
    todo = owed(c, turn, sid, str(e.get("last_assistant_message") or ""))
    if not todo:
        return
    if any(up.first_time(f"{sid}-stop-{turn['key']}-{i}") for i in range(TRIES)):
        return print(json.dumps({"decision": "block", "reason": "Not finished yet. Do this, then close with your whole answer again:\n- " + "\n- ".join(t for _, t in todo)}))
    if up.first_time(f"{sid}-stop-{turn['key']}-told"):
        print(json.dumps({"systemMessage": "Claude was sent back twice and still skipped: " + ", ".join(n for n, _ in todo) + "."}))


def main():
    e = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sid = e.get("session_id", "")
    if not isinstance(sid, str) or not re.fullmatch(r"[\w-]+", sid) or e.get("agent_id"):
        return
    kind = e.get("hook_event_name")
    if kind == "PreToolUse":
        before_tool(e, sid)
    elif kind == "Stop":
        stop(e, sid)
    elif kind == "SessionStart" and e.get("source") == "compact" and (up.SEEN / f"{sid}-coordinator").exists():
        say("SessionStart", additionalContext=coordinator(sid, again=True))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
