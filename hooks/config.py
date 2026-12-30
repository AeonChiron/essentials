#!/usr/bin/env python3
"""The pack's settings, and what the person chose for this chat. Every hook and script reads them here.

    python -I config.py set-mode SESSION auto [--host NAME]               every skill Claude may start is on
    python -I config.py set-mode SESSION custom SKILL ... [--host NAME]   only these are on
    python -I config.py set-mode SESSION skip                             the pack stays silent for the rest of this chat
    python -I config.py new-work SESSION open|ask|stay [--keep]           what happens when new work starts in a big chat; --keep: also in later chats
    python -I config.py host NAME                                         print a host's whole page, to use with any other model

NAME is jarvis or rosa, the voice Claude speaks with. set-mode can be run again at any moment of a chat, and changes nothing
but the choice; without --host the voice stays as it was.

A chat's `skill_mode` is None until essentials opens, "pending" until the person answers, then "auto" or "custom".

Settings from outside: ESSENTIALS_PROJECTS_DIR (or the older PROJECTS_HOME), ESSENTIALS_NEW_TAB_TOKENS,
ESSENTIALS_BREAK_MINUTES, ESSENTIALS_GUIDES (two paths under skills/, with a comma between them), and
ESSENTIALS_DEBUG=1, which writes swallowed errors to handoffs/seen/debug.log.
"""
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path
from uuid import uuid4

sys.dont_write_bytecode = True


def number(name, default):
    """A whole number above 0 from the environment; anything else keeps the default."""
    given = os.environ.get(name, "")
    return int(given) if given.isascii() and given.isdigit() and int(given) else default


HOOKS = Path(__file__).resolve().parent
SKILLS_DIR = HOOKS.parent / "skills"
HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
SEEN = HOME / "handoffs" / "seen"
PROJECTS = Path(os.environ.get("ESSENTIALS_PROJECTS_DIR") or os.environ.get("PROJECTS_HOME") or Path.home() / "Projects").expanduser()

BREAK_MINUTES = number("ESSENTIALS_BREAK_MINUTES", 60)          # how long a subscription keeps a main chat cached
NEW_TAB_TOKENS = number("ESSENTIALS_NEW_TAB_TOKENS", 64_000)    # what starting a new tab costs, counted as newly processed tokens
GUIDES = tuple(g.strip() for g in os.environ.get("ESSENTIALS_GUIDES", "").split(",") if g.strip()) or (
    "prompt-engineer/references/claude-code-skills.md", "coordinator2/references/fit-for-opus-5.6.md")     # how skills are written; how that fits the model

GROUPS = {
    "Core": ("prompt-engineer", "memory-engine", "coordinator", "token-optimization", "handoff", "internalize"),
    "Quality & Debug": ("proof", "cobra", "bug-free", "coordinator2"),
    "Planning & Cost": ("breakdown", "consultant", "x1", "agentbudget", "director"),
}
SKILLS = tuple(name for group in GROUPS.values() for name in group)
TYPED_ONLY = ("director",)                                      # disable-model-invocation: only the person can start it
OPENED_BY_SCRIPT = ("coordinator", "token-optimization")        # rules.py opens these pages
OPENED_BY_CLAUDE = ("prompt-engineer", "memory-engine")         # these run something as they open, so they need the Skill tool
ACTIVE = ("auto", "custom")
HOSTS = ("jarvis", "rosa")
NEW_WORK = {            # when new work starts in a big chat: what Claude does before it begins that work
    "open": "load the handoff skill, open the new chat for it, and say so in one line",
    "ask": "ask the person one short question, a new chat or here, and follow it",
    "stay": "go on here, and don't bring up a new chat again in this chat"}
HOST_AGAIN = 4          # messages between two short reminders of the voice; without them a voice fades in a long chat


def log_error(context):
    """Call it inside an `except`. Silent unless ESSENTIALS_DEBUG=1, and never a new problem of its own."""
    if os.environ.get("ESSENTIALS_DEBUG") != "1":
        return
    try:
        SEEN.mkdir(parents=True, exist_ok=True)
        with open(SEEN / "debug.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {context}\n{traceback.format_exc()}\n")
    except Exception:
        pass


def desktop():
    """Is this the desktop app? It cuts long text between steps, and has a sidebar and a wrap_up tool. A terminal has none of these."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("claude-desktop")


def note_file(sid, **new):
    """What the scripts remember about this chat between two calls, in one small file. New values join the old ones."""
    path = SEEN / f"{sid}-now.json"
    try:
        now = json.loads(path.read_text(encoding="utf-8"))
        now = now if isinstance(now, dict) else {}
    except (OSError, ValueError):
        now = {}
    if new:
        now.update(new)
        SEEN.mkdir(parents=True, exist_ok=True)
        fresh = SEEN / f"{sid}-{uuid4().hex[:8]}.tmp"
        fresh.write_text(json.dumps(now), encoding="utf-8")
        for wait in (.02, .1, .3, 0):       # Windows refuses the swap while another script reads the file
            try:
                os.replace(fresh, path)
                break
            except PermissionError:
                if not wait:
                    fresh.unlink(missing_ok=True)
                    raise
                time.sleep(wait)
    return now


def session_state(sid):
    """What the person chose: skill_mode, enabled_skills, host, and whether they skipped the pack in this chat."""
    now = note_file(sid)
    mode, chosen = now.get("skill_mode"), now.get("enabled_skills")
    return {"skill_mode": mode if mode in ("pending", *ACTIVE) else None,
            "enabled_skills": chosen if isinstance(chosen, list) else [],
            "host": now.get("host") if now.get("host") in HOSTS else None, "skipped": bool(now.get("skipped"))}


def skill_enabled(sid, name):
    state = session_state(sid)
    if state["skill_mode"] == "auto":
        return name in SKILLS and name not in TYPED_ONLY
    return state["skill_mode"] == "custom" and name in state["enabled_skills"]


def kept_file():
    return HOME / "handoffs" / "new-work.json"


def new_work(sid):
    """What the person chose for new work in a big chat: open, ask or stay. This chat's answer goes before the one kept for every chat; "" when there is none."""
    try:
        kept = json.loads(kept_file().read_text(encoding="utf-8")).get("choice")
    except (OSError, ValueError, AttributeError):
        kept = ""
    return next((c for c in (note_file(sid).get("new_work"), kept) if isinstance(c, str) and c in NEW_WORK), "")


def new_work_command(sid, choice="open|ask|stay"):
    return command(sid, choice).replace("set-mode", "new-work")


def before_new_work(sid, asked=False):
    """What Claude does before it begins new work in a big chat. asked: the question was put to the person in this chat already."""
    choice = new_work(sid)
    if choice:
        return NEW_WORK[choice]
    if asked:
        return f"{NEW_WORK['open']}. The person was asked about this before, so don't ask again; if they answered, record it first: {new_work_command(sid)}"
    return ("ask the person once, with one AskUserQuestion that holds two questions. Header \"New work\": \"This chat is big, so every step costs more. What should happen when new work starts?\" "
            "with Open new chats for me (Recommended): new work moves to its own chat, and I say so in one line; Ask me first: one short question each time; Stay here: no more stops in this chat. "
            "Header \"Next time\": \"Keep this for your next chats?\" with Just this chat; Every chat. "
            f"Record it with {new_work_command(sid)} (add --keep for every chat), and do what that prints")


def host_page(name):
    """How this host speaks. The two pages also work alone, pasted into any other model."""
    folder = SKILLS_DIR / "essentials" / "references"
    voice, _, reminder = (folder / f"host-{name}.md").read_text(encoding="utf-8").replace("\r\n", "\n").partition("\nReminder: ")
    return voice.strip() + "\n\n" + (folder / "host-shared.md").read_text(encoding="utf-8").replace("\r\n", "\n").strip(), reminder.strip()


def command(sid, choice):
    python = "python" if shutil.which("python") else "python3"
    return f'{python} -I "{(HOOKS / "config.py").as_posix()}" set-mode {sid} {choice}'


def choice_note(sid):
    """What Claude can't know by itself while the question is open: this chat's id."""
    return ("The person hasn't chosen yet who talks with them and how skills run in this chat. Ask it the way the essentials page says, "
            "and record the answer with one of these, where NAME is jarvis or rosa:\n"
            + "\n".join(command(sid, c) for c in ("auto --host NAME", "custom SKILL SKILL ... --host NAME", "skip")))


def mode_note(sid):
    state = session_state(sid)
    voice = f"Host: {state['host'].title()}. " if state["host"] else ""
    if new_work(sid):
        voice += f"New work in a big chat: {new_work(sid)}. To change it: {new_work_command(sid)} (--keep for every chat). "
    if state["skill_mode"] == "auto":
        return f"{voice}Skills in this chat: auto. To change it: {command(sid, 'custom SKILL SKILL ...')} (add --host NAME for the other host)"
    on = state["enabled_skills"]
    return (f"{voice}Skills in this chat: custom. On: {', '.join(on)}. Off: {', '.join(s for s in SKILLS if s not in on) or 'none'}. "
            f"To add one: {command(sid, 'custom ' + ' '.join(on))} SKILL. For all of them: {command(sid, 'auto')}")


def set_mode(sid, mode, chosen=(), host=None):
    chosen = list(dict.fromkeys(c.split(":")[-1] for name in chosen for c in name.split(",") if c))
    unknown = [c for c in chosen if c not in (*SKILLS, "essentials")]
    chosen = [s for s in SKILLS if s in chosen]
    if not re.fullmatch(r"[\w-]+", sid) or mode not in (*ACTIVE, "skip") or (mode != "custom" and (chosen or unknown)):
        return "usage: config.py set-mode SESSION auto | custom SKILL ... | skip, and --host NAME after the first two"
    if host and host not in HOSTS:
        return f"unknown host: {host}. Choose from: {', '.join(HOSTS)}"
    if unknown:
        return f"unknown: {', '.join(unknown)}. Choose from: {', '.join(SKILLS)}"
    if mode == "custom" and not chosen:
        return "custom needs at least one skill; use skip to go without the pack"
    note_file(sid, skill_mode=None if mode == "skip" else mode, enabled_skills=chosen, skipped=mode == "skip",
              **({"host": host} if host or mode == "skip" else {}))
    return ""


def set_new_work(sid, choice, keep=False):
    if not re.fullmatch(r"[\w-]+", sid) or choice not in NEW_WORK:
        return "usage: config.py new-work SESSION open|ask|stay, and --keep for every chat"
    note_file(sid, new_work=choice)
    if keep:
        kept_file().parent.mkdir(parents=True, exist_ok=True)
        kept_file().write_text(json.dumps({"choice": choice}), encoding="utf-8")
    return ""


def main(argv):
    if len(argv) == 2 and argv[0] == "host" and argv[1].lower() in HOSTS:
        return print("\n\n".join(host_page(argv[1].lower())))
    if argv[:1] == ["new-work"]:
        words = [a for a in argv[1:] if a != "--keep"]
        problem = set_new_work(*words, keep="--keep" in argv) if len(words) == 2 else set_new_work("", "")
        if problem:
            sys.exit(problem)
        return print(f"Saved for {'every' if '--keep' in argv else 'this'} chat. When new work starts, also what they asked for just now: {NEW_WORK[words[1]]}.")
    host = None
    if "--host" in argv:
        i = argv.index("--host")
        host, argv = " ".join(argv[i + 1:i + 2]).lower() or "none given", argv[:i] + argv[i + 2:]
    if len(argv) < 3 or argv[0] != "set-mode":
        sys.exit(__doc__)
    sid = argv[1]
    problem = set_mode(sid, argv[2], argv[3:], host)
    if problem:
        sys.exit(problem)
    if argv[2] == "skip":
        return print("Saved: the pack is off in this chat. Do what the person asked, as if essentials had never opened.")
    sys.path.insert(0, str(HOOKS))
    import rules
    print("\n\n".join(rules.start_pack(sid)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
