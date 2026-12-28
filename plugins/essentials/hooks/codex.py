#!/usr/bin/env python3
"""Runs the pack's own rules on Codex's events. The rules stay in rules.py, user_prompt.py, memory.py and limit.py; none is written here.

Codex tells a hook what happens; the rules want to read a chat in Claude Code's form. So every event is written to a small
record in that form, in the plugin's data folder, and the rule scripts read that. Codex's own chat file is used for one
thing only, the size of the chat, because its form may change; if it does, only the notes about big chats fall silent.

Any problem ends in silence and exit code 0, so a message is never lost. What went wrong is told at the next start.
"""
import contextlib
import io
import json
import os
import re
import runpy
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import host


def trouble():
    """Remember what went wrong; the next start tells the person."""
    with contextlib.suppress(Exception):
        host.data().mkdir(parents=True, exist_ok=True)
        (host.data() / "last-error.txt").write_text(f"{now()}\n{traceback.format_exc()}", encoding="utf-8")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


try:
    import rules
    import user_prompt as up
except Exception:
    trouble()
    sys.exit(0)

SKILLS = HERE.parent / "skills"
NAMES = sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file())
ANY = "|".join(map(re.escape, NAMES))
MENTION = re.compile(rf"\[?(?<![\w$])\$(?:essentials:)?({ANY})(?![\w-])(?:\]\([^)]*\))?")      # $x1, $essentials:x1 or the app's link
SHORT = re.compile(rf"(?<![\w$])\$({ANY})(?![\w:-])")      # Codex opens a skill only by its long name
PAGE = re.compile(rf"(?:^|[\\/\s\"'=(])({ANY})[\\/]+SKILL\.md", re.I)
ORIGINAL = re.compile(r"\.claude[\\/]", re.I)      # reading an original to change it isn't opening the skill
PATCHED = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)
DONE = re.compile(r"^\W*Director:\W*(finished|your turn|off)\b", re.I | re.M)
KEYS = re.compile(r"\b(?:sk|rk|pk|ghp|gho|ghs|github_pat|glpat|hf|xox[abeprs])[-_][\w-]{16,}|\b(?:AKIA|AIza)[\w-]{12,}|(?i:(?<=password)|(?<=passwd)|(?<=secret)|(?<=token)|(?<=api_key)|(?<=api-key)|(?<=apikey))[\"']?\s*[=:]\s*[\"']?[^\s\"']{6,}")
CUT = 8000              # Codex gives GPT only this much of a page the person calls by name, and doesn't say so
GARBLED = re.compile("[\u00c3\u00c2][\u00a0-\u00bf\u0152-\u0192\u02c6\u02dc\u2013-\u2122]|\u00e2(?:\u20ac|\u2020)")      # UTF-8 read as something else
READ = "`Get-Content -Raw -Encoding utf8`"
KEEP = 2000             # characters of a command's output kept in the record
TAIL = 600_000          # bytes of Codex's chat file searched for the size


# ---------- the record ----------

def record(sid, agent=""):
    base = up.HOME / "projects" / "codex"
    # A short name for a helper: the whole path has to stay under the 260 characters Windows allows.
    return base / sid / "subagents" / f"{agent[-12:]}.jsonl" if agent else base / f"{sid}.jsonl"


def write(path, *lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        for line in lines:      # no spaces: memory.py finds its lines by their exact form
            f.write(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n")


def said(e, text, **more):
    return {"type": "user", "timestamp": now(), "message": {"role": "user", "content": text}, **more}


def reply(e, content, end="", when=""):
    return {"type": "assistant", "timestamp": when or now(), "message": {
        "id": f"{e.get('turn_id')}{end}", "role": "assistant", "model": e.get("model"),
        "usage": {"input_tokens": size(e.get("codex_transcript"))}, "content": content}}


def call(e, name, given, i=0, when=""):
    return reply(e, [{"type": "tool_use", "id": use_id(e, i), "name": name, "input": given}], when=when)


def result(e, text, i=0, bad=False):
    return said(e, [{"type": "tool_result", "tool_use_id": use_id(e, i), "content": text, **({"is_error": True} if bad else {})}])


def use_id(e, i):
    return "toolu_" + re.sub(r"\W", "_", str(e.get("tool_use_id") or e.get("turn_id"))) + f"_{i}"


def size(path):
    """How many tokens the last request held, from the end of Codex's chat file; 0 when it can't be found."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, f.seek(0, 2) - TAIL))
            for line in reversed(f.read().split(b"\n")):
                if b'"token_count"' in line and b"last_token_usage" in line:
                    return int(json.loads(line)["payload"]["info"]["last_token_usage"]["input_tokens"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return 0


def hide(text):
    """Keys and passwords don't go in the record."""
    return KEYS.sub(" [key hidden]", text)


def last_time(path):
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    except OSError:
        return now()


def shorten(text):
    """The record keeps the two ends of long output, and the proof that a writing guide was printed whole."""
    text = hide(text)
    if len(text) <= KEEP:
        return text
    kept = f"{text[:KEEP // 2]}\n[...]\n{text[-KEEP // 2:]}"
    for guide in rules.GUIDES:
        first, last = rules.headings(guide)
        if first in text and last in text:
            kept += f"\n{first}\n{last}"
    return kept


# ---------- asking the original scripts ----------

def ask(run, event):
    """Run one of them on this event; what it printed, as a dict. One that fails doesn't take the others with it."""
    out, real = io.StringIO(), sys.stdin
    sys.stdin = io.TextIOWrapper(io.BytesIO(json.dumps(event).encode()), encoding="utf-8")
    try:
        with contextlib.redirect_stdout(out):
            run()
        return json.loads(out.getvalue() or "{}")
    except (Exception, SystemExit):
        trouble()
        return {}
    finally:
        sys.stdin = real


def answer(event, answers):
    """One answer to Codex out of several: a refusal or a stop counts first, notes are put together."""
    answers = [a for a in answers if a]
    inner = [a.get("hookSpecificOutput") or {} for a in answers]
    out = {}
    refused = next((i for i in inner if i.get("permissionDecision") == "deny"), None)
    if refused:
        return print(json.dumps({"hookSpecificOutput": {**refused, "hookEventName": event}}))
    halted = next((a for a in answers if a.get("continue") is False), None)
    blocks = [a["reason"] for a in answers if a.get("decision") == "block"]
    if halted:
        out.update({"continue": False, "stopReason": halted.get("stopReason", "")})
    elif blocks:
        out.update(decision="block", reason="\n\n".join(blocks))
    told = [a["systemMessage"] for a in answers if a.get("systemMessage")]
    if told:
        out["systemMessage"] = " ".join(told)
    notes = [i["additionalContext"] for i in inner if i.get("additionalContext")]
    if notes:
        out["hookSpecificOutput"] = {"hookEventName": event, "additionalContext": "\n\n".join(notes)}
    if out:
        print(json.dumps(out))


def note(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}} if text else {}


# ---------- the moments ----------

def start(e, sid, path):
    """The wake-up line, with what each skill is for unless Codex already shows that. After a summary, coordinator's page again."""
    answers = []
    if e.get("source") == "compact":
        write(path, {"type": "system", "subtype": "compact_boundary", "timestamp": now()})
        answers.append(ask(rules.main, e))
    text = json.loads((HERE / "wake.json").read_text(encoding="utf-8"))["hookSpecificOutput"]["additionalContext"]
    if not descriptions_shown():
        text += "\n\nWhat each is for. Open one by reading its SKILL.md:\n" + "\n".join(
            f"- {n}: {about(n)}" for n in NAMES if n not in ("essentials", "director"))
    if os.name == "nt":
        text += f"\n\nThe pages and the project files are UTF-8. Read them with {READ}, because plain `Get-Content` garbles signs such as \u00e9, \u00d7 and \u2013, and write them as UTF-8 too."
    answers.append(note("SessionStart", text))
    broken = up.HOME / "last-error.txt"
    if broken.is_file():
        answers.append({"systemMessage": f"A rule script of essentials failed since the last start. What happened is in {broken.with_suffix('.seen.txt')}."})
        broken.replace(broken.with_suffix(".seen.txt"))
    return answers


def descriptions_shown():
    try:
        import tomllib
        settings = tomllib.loads((Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml").read_text(encoding="utf-8"))
        return settings.get("features", {}).get("omit_skill_descriptions") is False
    except Exception:
        return False


def about(name):
    found = re.search(r"^description: (.+)$", (SKILLS / name / "SKILL.md").read_text(encoding="utf-8"), re.M)
    return found[1].strip("\"'") if found else ""


def message(e, sid, path):
    text = MENTION.sub(r"$\1", str(e.get("prompt") or ""))
    first = ask(up.main, {**e, "prompt": text})
    if first.get("decision") == "block":
        return [first]              # it never reached GPT, so it isn't in the record either
    write(path, said(e, hide(text), origin={"kind": "human"}))
    answers = [first]
    short = set(SHORT.findall(str(e.get("prompt") or "")))
    for name in dict.fromkeys(MENTION.findall(text)):
        if name in short:
            answers.append(note("UserPromptSubmit", f"The person called the skill {name} by its short name. Read {(SKILLS / name / 'SKILL.md').as_posix()} now and work by it."))
        else:
            answers.append(note("UserPromptSubmit", rest_of(name)))
        answers.append(opened(e, sid, path, name, "UserPromptSubmit", typed=True))
    if "director" in MENTION.findall(text):
        off = re.search(r"\$director\W+off\b", text, re.I)
        up.note_file(sid, director=not off)
    return answers


def rest_of(name):
    """What Codex cut off from a long page, from the start of the line it was cut in."""
    raw = (SKILLS / name / "SKILL.md").read_bytes()       # as Codex counts it: Git on Windows may have made the line ends longer
    page = raw.decode("utf-8")
    if len(raw) <= CUT:
        return ""
    return f"Codex cut the page of the skill {name} short. This is its end, from the line where it stops:\n\n" + page[page.rfind("\n", 0, CUT - 200) + 1:].replace("\r\n", "\n")


def opened(e, sid, path, name, event, typed=False):
    """A skill's page was opened: Claude Code has a tool for that, Codex reads the file. What the pack does at that moment happens here."""
    key = "skill_" + name.replace("-", "_")
    write(path, call(e, "Skill", {"skill": f"essentials:{name}"}, key), result(e, "", key),
          said(e, f"Base directory for this skill: {SKILLS / name}", isMeta=True))        # history.py counts a skill by this line
    got = ask(rules.main, {**e, "hook_event_name": "PreToolUse", "tool_name": "Skill", "tool_input": {"skill": f"essentials:{name}"}})
    inner = got.get("hookSpecificOutput") or {}
    if inner.get("permissionDecision") == "deny":
        return {} if typed else {"decision": "block", "reason": inner["permissionDecisionReason"]}
    text = [inner.get("additionalContext", "")]
    if name == "memory-engine":
        up.note_file(sid, memory=True)
        out, here = io.StringIO(), Path.cwd()
        with contextlib.redirect_stdout(out), contextlib.suppress(Exception):
            os.chdir(e.get("cwd") or here)
            memory().open_()
        os.chdir(here)
        text.append("memory-engine opened by itself:\n\n" + out.getvalue().strip())
    return note(event, "\n\n".join(t for t in text if t))


def memory():
    sys.path.insert(0, str(SKILLS / "memory-engine" / "scripts"))
    import memory
    return memory


def files_in(e):
    patch = str((e.get("tool_input") or {}).get("command") or "")
    return patch, list(dict.fromkeys(str(Path(e.get("cwd") or ".") / f) for f in PATCHED.findall(patch)))


def before(e, sid, path):
    given = e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    if e.get("tool_name") == "apply_patch":
        patch, files = files_in(e)
        calls = [("Edit", {"file_path": f, **({"new_string": hide(patch)} if i == 0 else {})}) for i, f in enumerate(files)]
    elif str(e.get("tool_name")).endswith("update_plan"):
        calls = [("update_plan", {"items": given.get("plan") or []})]
    else:
        calls = [("Agent", given)]
    write(path, *(call(e, name, asked, i) for i, (name, asked) in enumerate(calls)))
    answers = []
    for name, asked in calls:
        answers.append(ask(rules.main, {**e, "tool_name": name, "tool_input": asked}))
        if (answers[-1].get("hookSpecificOutput") or {}).get("permissionDecision") == "deny":
            write(path, *(result(e, "refused", i, bad=True) for i in range(len(calls))))
            return answers[-1:]
    if calls and calls[0][0] != "Edit":
        write(path, result(e, ""))
    return answers


def after(e, sid, path):
    if e.get("tool_name") == "apply_patch":
        write(path, *(result(e, "", i) for i in range(len(files_in(e)[1]))))
        return []
    given = e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    if e.get("tool_name") == "view_image":
        write(path, call(e, "Read", {"file_path": str(given.get("path") or "")}), result(e, "a picture"))
        return []
    command, got = str(given.get("command") or ""), e.get("tool_response")
    got = got if isinstance(got, str) else json.dumps(got, ensure_ascii=False)
    write(path, call(e, "Bash", {"command": hide(command)}, when=last_time(path)), result(e, shorten(got)))
    garbled = [note("PostToolUse", f"Some signs in this output are garbled: the file is UTF-8. Read it again with {READ}, and don't write the garbled text back.")] if GARBLED.search(got) else []
    if e.get("agent_id") or rules.WRITES.search(command):
        return [] if e.get("agent_id") else garbled
    names = [m[1].lower() for m in PAGE.finditer(command) if not ORIGINAL.search(command[max(0, m.start() - 60):m.end()])]
    return garbled + [opened(e, sid, path, n, "PostToolUse") for n in dict.fromkeys(names)]


def stop(e, sid, path):
    last = str(e.get("last_assistant_message") or "")
    write(path, reply(e, [{"type": "text", "text": last}], "-end"))
    on = up.note_file(sid)
    answers = [ask(rules.main, e)]
    if on.get("memory"):
        answers.append(ask(lambda: memory().close(), e))
    if on.get("director"):
        answers.append(director(e, sid, last))
    sent_back = [a["reason"] for a in answers if a.get("decision") == "block"]
    if sent_back and not any(a.get("continue") is False for a in answers):
        write(path, said(e, "Stop hook feedback:\n" + "\n".join(sent_back), isMeta=True))
    return answers


def director(e, sid, last):
    """Claude Code lets a second model judge whether the run may stop. Codex skips such hooks, so GPT answers the same questions itself,
    in one line this looks for. The limit of six replies is the original's."""
    limit = ask(lambda: runpy.run_path(str(SKILLS / "director" / "limit.py")), e)
    said_so = DONE.search(last)
    if said_so:
        if said_so[1].lower() != "your turn":
            up.note_file(sid, director=False)
        return {}
    return limit or {"decision": "block", "reason": (SKILLS / "director" / "check.md").read_text(encoding="utf-8").strip()}


def main():
    e = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    if not re.fullmatch(r"[\w-]+", str(e.get("session_id") or "")):
        return
    sid, kind, agent = host.chat_id(e["session_id"]), e.get("hook_event_name"), re.sub(r"[^\w-]", "", str(e.get("agent_id") or ""))
    path = record(sid, agent)
    if agent:                       # a helper: kept for `proof`, which asks whether one really looked; the rules are for the main chat
        if kind == "PostToolUse":
            after(e, sid, path)
        return
    e = {**e, "session_id": sid, "transcript_path": str(path), "codex_transcript": e.get("transcript_path")}      # the rules read our record
    moment = {"SessionStart": start, "UserPromptSubmit": message, "PreToolUse": before, "PostToolUse": after, "Stop": stop}.get(kind)
    if moment:
        answer(kind, moment(e, sid, path))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        trouble()
