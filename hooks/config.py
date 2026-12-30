#!/usr/bin/env python3
"""The pack's settings, and what the person chose for this chat. Every hook and script reads them here.

    python -I config.py set-mode SESSION auto [--host NAME]               every skill Claude may start is on
    python -I config.py set-mode SESSION custom SKILL ... [--host NAME]   only these are on
    python -I config.py set-mode SESSION skip                             the pack stays silent for the rest of this chat
        [--keep project|every]                                            also in later chats: of this project, or everywhere
    python -I config.py new-work SESSION open|ask|stay [--keep]           what happens when new work starts in a big chat; --keep: also in later chats
    python -I config.py host NAME                                         print a host's whole page, to use with any other model

NAME is jarvis or rosa, the voice Claude speaks with; for set-mode also both (one or the other, by chat) or none. set-mode can
be run again at any moment of a chat, and changes nothing but the choice; without --host the voice stays as it was.

Every chat starts with the person's usual settings; those of the project go before them. With nothing saved the skills run in auto.
The first answer after they were saved or changed opens with one line that says so (`settings_line`), and rules.py and route.py look for
it. Later chats don't repeat it. Without
--keep a choice holds just for this chat and leaves the usual settings alone. Each person has their own, also in a shared project.
A chat's `skill_mode` is "auto", "custom", None after skip, or "pending" while someone who had skipped is asked again.

Settings from outside: ESSENTIALS_PROJECTS_DIR (or the older PROJECTS_HOME), ESSENTIALS_SHARED_DIR, ESSENTIALS_NEW_TAB_TOKENS,
ESSENTIALS_PERSON (who uses this copy, where it wasn't synced from an account), ESSENTIALS_BREAK_MINUTES, ESSENTIALS_GUIDES (two paths under skills/, with a comma between them), and
ESSENTIALS_DEBUG=1, which writes swallowed errors to handoffs/seen/debug.log.
"""
import contextlib
import functools
import hashlib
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
GPT_GUIDES = ("prompt-engineer/references/for-gpt.md",)         # the same for a page that GPT reads, in Codex
# What only one of the two apps understands. It goes in that app's version, and nowhere else.
CLAUDE_ONLY = re.compile(r"disable-model-invocation|user-invocable|disallowed-tools|argument-hint|\bcontext: fork\b|AskUserQuestion|\$ARGUMENTS\b|\$\{CLAUDE_(?:SKILL_DIR|SESSION_ID|PROJECT_DIR|EFFORT)\}|^!`", re.M)
CODEX_ONLY = re.compile(r"allow_implicit_invocation|agents/openai\.yaml|developer_instructions|\.codex/agents/")

GROUPS = {
    "Core": ("prompt-engineer", "memory-engine", "coordinator", "token-optimization", "handoff", "internalize", "injector"),
    "Quality & Debug": ("proof", "cobra", "bug-free", "coordinator2"),
    "Planning & Cost": ("breakdown", "consultant", "x1", "agentbudget", "director"),
}
SKILLS = tuple(name for group in GROUPS.values() for name in group)
OPENED_BY_SCRIPT = ("coordinator", "token-optimization")        # rules.py opens these pages
OPENED_BY_CLAUDE = ("prompt-engineer", "memory-engine")         # these run something as they open, so they need the Skill tool
ACTIVE = ("auto", "custom")
HOSTS = ("jarvis", "rosa")
HOST_CHOICES = (*HOSTS, "both", "none")
NEW_WORK = {            # when new work starts in a big chat: what Claude does before it begins that work
    "open": "load the handoff skill, open the new chat for it, and say so in one line",
    "ask": "ask the person one short question, a new chat or here, and follow it",
    "stay": "go on here, and don't bring up a new chat again in this chat"}
HOST_AGAIN = 4          # messages between two short reminders of the voice; without them a voice fades in a long chat


# Passwords and keys never need repeating, so nothing the scripts keep holds one. A bare word after "password is" counts too.
SECRETS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY[\s\S]*?(?:-----END[^\n]*|\Z)"
    r"|\b(?:sk-[\w-]{8,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|xox[a-z]-[\w-]{10,}|eyJ[\w-]{10,}\.[\w.-]+)"
    r"|(?<=://)[^\s:/@]+:[^\s/@]+(?=@)"
    r"|(?i:(?<=\bbearer )[\w.~+/=-]{8,})"
    r"|(?i:(?:\bpass(?:word|wd|code|wort|phrase)|\bpwd|\bapi[_ -]?key|\bsecret|\btoken)\b[\"']?\s*(?:[:=]|->)\s*)[\"']?[^\s\"']{4,}"
    r"|(?i:\b(?:password|passcode|passphrase|passwort|pwd)\s+(?:is|ist|was)\s+)[\"']?[^\s\"']{4,}"
    r"|(?i:\b(?:key|pass|login|secret|token)\s+is\s+)[\"']?(?=[^\s\"']*\d)[^\s\"']{6,}"
    r"|(?<![\w/\\.-])[A-Za-z0-9_\-#+=]{40,}(?![\w/\\.-])")


def hide(text):
    return SECRETS.sub("[hidden: looks like a password or key]", text)


def private(path):
    """The folder of what the scripts remember about a chat, which holds the person's words: only they can open it."""
    path.mkdir(parents=True, exist_ok=True)
    if os.name != "nt" and path.stat().st_mode & 0o77:
        path.chmod(0o700)
    return path


HELD = {}               # the locks this process has, so that a function under a lock can call another one


@contextlib.contextmanager
def alone(name):
    """One script at a time reads and changes this chat's notes: calls that run side by side would lose each other's. A lock that
    doesn't come within ten seconds is passed over, because the work never stops for it."""
    if HELD.get(name):
        HELD[name] += 1
        try:
            yield
        finally:
            HELD[name] -= 1
        return
    file = None
    try:
        file = open(private(SEEN) / f"{name}.lock", "a+")
        for _ in range(500):
            try:
                if os.name == "nt":
                    import msvcrt
                    file.seek(0)
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                time.sleep(.02)
    except OSError:
        log_error(f"lock {name}")
    HELD[name] = 1
    try:
        yield
    finally:
        HELD[name] = 0
        if file:
            if os.name == "nt":
                with contextlib.suppress(OSError):
                    import msvcrt
                    file.seek(0)
                    msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            file.close()


def one_at_a_time(work):
    """For a function that reads a chat's notes, thinks, and writes them back. Its first argument is the chat."""
    @functools.wraps(work)
    def inside(sid, *a, **k):
        with alone(sid):
            return work(sid, *a, **k)
    return inside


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


def broke(script):
    """A script of the pack crashed. It never stops the work, but the person hears it, once a day for each fault, so that a broken
    rule can't pass for a kept one. Call it inside an `except`."""
    log_error(script)
    try:
        kind, fault, trace = sys.exc_info()
        spot = traceback.extract_tb(trace)[-1]
        where = f"{Path(spot.filename).name}, line {spot.lineno}: {kind.__name__}: {str(fault)[:120]}"
        SEEN.mkdir(parents=True, exist_ok=True)
        os.close(os.open(SEEN / f"broke-{time.strftime('%Y-%m-%d')}-{hashlib.sha256(where.encode()).hexdigest()[:10]}", os.O_CREAT | os.O_EXCL))
        print(json.dumps({"systemMessage": f"Essentials has a fault, so one of its checks didn't run ({where}). Your work goes on. Ask Claude to fix it with bug-free."}))
    except Exception:
        pass


def desktop():
    """Is this the desktop app? It cuts long text between steps, and has a sidebar and a wrap_up tool. A terminal has none of these."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("claude-desktop")


def in_project():
    """Is this a claude.ai project? Every chat there starts on a fresh machine, and no hook sees the answers Claude posts."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_projects"


def shared():
    """The folder all chats of a claude.ai project share, for what has to outlive one chat. None anywhere else."""
    folder = Path(os.environ.get("ESSENTIALS_SHARED_DIR") or "/mnt/project-files")
    return folder / "essentials" if in_project() and folder.is_dir() else None


def own_file(name):
    """A file that belongs to one person. On their PC that is their own folder. In a claude.ai project several people share the
    files, so the name carries a print of the account this copy of the pack was synced for; it doesn't say who that is. None when
    there is no such account."""
    parts = HOOKS.parts
    who = os.environ.get("ESSENTIALS_PERSON") or (parts[parts.index("synced") + 1] if "synced" in parts[:-2] else "")
    folder = shared()
    if in_project() and not (folder and who):
        return None             # nobody can tell whose it would be, so it holds just for this chat
    if folder:
        name = f"-{hashlib.sha256(who.encode()).hexdigest()[:12]}.".join(name.rsplit(".", 1))
    return (folder or HOME / "handoffs") / name


def settings_file():
    return own_file("settings.json")


def saved_settings():
    try:
        found = json.loads(settings_file().read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def write_settings(found):
    path = settings_file()
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(found, indent=1), encoding="utf-8")


def place(sid):
    """What "this project" means: the claude.ai project, or the folder the chat started in."""
    return "this" if in_project() else str(note_file(sid).get("cwd") or "").replace("\\", "/").rstrip("/").casefold()


def pick_host(sid, choice):
    """both: one of the two, the same one for the whole chat."""
    if choice == "both":
        return HOSTS[int(hashlib.sha256(sid.encode()).hexdigest(), 16) % len(HOSTS)]
    return choice if choice in HOSTS else None


def in_force(sid, found):
    """Where the settings of this chat were saved, and what they are. Nothing when none were saved."""
    mine = (found.get("projects") or {}).get(place(sid))
    return (f"project {place(sid)}", mine) if mine else ("every", found.get("every") or {})


def heard(sid, found):
    """Did an earlier chat already tell this person these settings, or ask for them? Then this chat doesn't repeat it."""
    where, chosen = in_force(sid, found)
    return (found.get("said") or {}).get(where) == chosen if chosen else bool(found.get("asked"))


@one_at_a_time
def begin(sid, cwd=""):
    """The first script that runs in a chat gives it the saved settings, or auto. Later calls change nothing."""
    now = note_file(sid)
    known = now.get("skill_mode") or now.get("skipped")
    late = known and not now.get("kept") and not now.get("greeted")       # nothing was saved when this chat began, or an older version began it
    if known and not late and not (now.get("early") and shared()):
        return
    if "cwd" not in now:
        note_file(sid, cwd=str(cwd or ""))
    found = saved_settings()
    every, mine = found.get("every") or {}, (found.get("projects") or {}).get(place(sid)) or {}
    chosen = {**every, **mine}
    if late and not chosen:
        return
    mode = chosen.get("mode") if chosen.get("mode") in (*ACTIVE, "skip") else "auto"
    host = chosen.get("host") if chosen.get("host") in HOST_CHOICES else "none"
    note_file(sid, skill_mode=None if mode == "skip" else mode, skipped=mode == "skip", enabled_skills=chosen.get("skills") or [],
              host=pick_host(sid, host), host_choice=host, kept="project" if mine else "every" if every else "", asked_settings=bool(found.get("asked")) or not settings_file(),
              **({"greeted": True} if heard(sid, found) else {}),
              early=in_project() and not shared())          # the shared files weren't there yet: look once more when they are


def settings_line(sid):
    """The line that opens the first answer of a chat. With nothing saved, and nobody asked yet, it is the question itself."""
    state, now = session_state(sid), note_file(sid)
    skills = {"auto": "auto", "custom": f"custom ({', '.join(state['enabled_skills'])})"}.get(state["skill_mode"], "")
    host = state["host"].title() if state["host"] else "no host"
    if now.get("host_choice") == "both" and state["host"]:
        host += " this time (Rosa and Jarvis take turns)"
    these = f"{host} and {skills}" if skills else "skills off"
    whose = {"project": "your settings for this project", "every": "your usual settings", "chat": "just for this chat"}.get(now.get("kept"))
    if whose:
        return f"Essentials: {whose}, {these}. Want {'to change them' if now['kept'] == 'chat' else 'different ones just for now'}? Say so at any time."
    line = f"Essentials: {'skills ' + skills if skills else 'skills off'}, {host}, nothing saved yet."
    if now.get("asked_settings"):
        return f'{line} To choose yours, say "change settings".'
    return (f"{line} Would you like Rosa, Jarvis, both by turns, or no host? And auto or custom? "
            "I can keep that as your usual settings, so you never have to say it again. You can change them at any time.")


def greeting(sid):
    """What Claude is told until its first answer has shown the settings."""
    now = note_file(sid)
    if now.get("greeted"):
        return ""
    record = command(sid, "auto|custom SKILL ...|skip --host rosa|jarvis|both|none")
    more = ""
    if now.get("kept") in ("every", "project"):
        more = ("\nIf their message holds a task, start on it with these settings. If it holds none and the app has question buttons, add one question with two buttons: "
                f"their usual settings, named, or different ones just for now. Different ones: {record}, without --keep, so the usual ones stay.")
    elif not now.get("kept") and not now.get("asked_settings"):
        more = (" Do the work in auto meanwhile. Where the app has question buttons, ask it with those as well. When they answer, record it: "
                f"{record}, with --keep every when they want it as their usual settings, or --keep project for this project alone.")
    return f'The first line of your first answer in this chat is this, word for word, above anything else: "{settings_line(sid)}"{more}'


def greeted(sid):
    """The first answer showed the line, so no other chat says it again until the settings change."""
    now = note_file(sid)
    if not now.get("greeted") and now.get("kept") in ("every", "project"):
        with alone("settings"):
            found = saved_settings()
            where, chosen = in_force(sid, found)
            if chosen:
                found.setdefault("said", {})[where] = chosen
                write_settings(found)
    if not now.get("greeted") and not now.get("kept") and not now.get("asked_settings"):
        write_settings({**saved_settings(), "asked": time.strftime("%Y-%m-%d")})
    note_file(sid, greeted=True)


def plain(text):
    """Text without marks and line breaks, to find a sentence in an answer."""
    return " ".join(re.sub(r"[*_`>#\"\u201c\u201d]", " ", str(text)).split()).casefold()


def note_file(sid, **new):
    """What the scripts remember about this chat between two calls, in one small file. New values join the old ones."""
    if new:
        with alone(sid):
            return _note(sid, new)
    return _note(sid, new)


def _note(sid, new):
    path = SEEN / f"{sid}-now.json"
    try:
        now = json.loads(path.read_text(encoding="utf-8"))
        now = now if isinstance(now, dict) else {}
    except (OSError, ValueError):
        now = {}
    if new:
        now.update(new)
        fresh = private(SEEN) / f"{sid}-{uuid4().hex[:8]}.tmp"
        with open(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
            f.write(json.dumps(now))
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
        return name in SKILLS
    return state["skill_mode"] == "custom" and name in state["enabled_skills"]


def kept_file():
    return own_file("new-work.json")


def new_work(sid):
    """What the person chose for new work in a big chat: open, ask or stay. This chat's answer goes before the one kept for every chat; "" when there is none.
    In a claude.ai project it is open unless they said otherwise: a thread there can't stop to ask without standing still."""
    try:
        kept = json.loads(kept_file().read_text(encoding="utf-8")).get("choice")
    except (OSError, ValueError, AttributeError):
        kept = ""
    return next((c for c in (note_file(sid).get("new_work"), kept) if isinstance(c, str) and c in NEW_WORK), "open" if in_project() else "")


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


def python():
    """What Python is called here. A Mac has only python3."""
    return "python" if shutil.which("python") else "python3"


def command(sid, choice):
    return f'{python()} -I "{(HOOKS / "config.py").as_posix()}" set-mode {sid} {choice}'


def choice_note(sid):
    """What Claude can't know by itself while the question is open: this chat's id."""
    return ("The person hasn't chosen yet who talks with them and how skills run in this chat. Ask it the way the essentials page says, "
            "and record the answer with one of these, where NAME is jarvis or rosa:\n"
            + "\n".join(command(sid, c) for c in ("auto --host NAME", "custom SKILL SKILL ... --host NAME", "skip")))


def mode_note(sid):
    state = session_state(sid)
    voice = f"Host: {state['host'].title()}. " if state["host"] else ""
    voice += "Without --keep a choice holds just for this chat. --keep every makes it their usual settings, --keep project only for this project; hosts are rosa, jarvis, both or none. "
    if new_work(sid):
        voice += f"New work in a big chat: {new_work(sid)}. To change it: {new_work_command(sid)} (--keep for every chat). "
    if state["skill_mode"] == "auto":
        return f"{voice}Skills in this chat: auto. To change it: {command(sid, 'custom SKILL SKILL ...')} (add --host NAME for the other host)"
    on = state["enabled_skills"]
    return (f"{voice}Skills in this chat: custom. On: {', '.join(on)}. Off: {', '.join(s for s in SKILLS if s not in on) or 'none'}. "
            f"To add one: {command(sid, 'custom ' + ' '.join(on))} SKILL. For all of them: {command(sid, 'auto')}")


def set_mode(sid, mode, chosen=(), host=None, keep=""):
    chosen = list(dict.fromkeys(c.split(":")[-1] for name in chosen for c in name.split(",") if c))
    unknown = [c for c in chosen if c not in (*SKILLS, "essentials")]
    chosen = [s for s in SKILLS if s in chosen]
    if not re.fullmatch(r"[\w-]+", sid) or mode not in (*ACTIVE, "skip") or (mode != "custom" and (chosen or unknown)):
        return "usage: config.py set-mode SESSION auto | custom SKILL ... | skip, and --host NAME after the first two"
    if host and host not in HOST_CHOICES:
        return f"unknown host: {host}. Choose from: {', '.join(HOST_CHOICES)}"
    if keep and keep not in ("project", "every"):
        return "--keep takes project or every"
    if keep and not settings_file():
        return "nothing can be kept here: this copy of the pack belongs to no account, and other people of this project may share its files. Record it without --keep, for this chat"
    if unknown:
        return f"unknown: {', '.join(unknown)}. Choose from: {', '.join(SKILLS)}"
    if mode == "custom" and not chosen:
        return "custom needs at least one skill; use skip to go without the pack"
    note_file(sid, skill_mode=None if mode == "skip" else mode, enabled_skills=chosen, skipped=mode == "skip", kept=keep or "chat", early=False,
              **({"host": pick_host(sid, host), "host_choice": host or "none"} if host or mode == "skip" else {}),
              **({"greeted": True} if mode == "skip" else {}))
    if keep:
        with alone("settings"):
            found = saved_settings()
            new = {"mode": mode, "skills": chosen, "host": note_file(sid).get("host_choice") or "none"}
            if keep == "every":
                found["every"] = new
                (found.get("projects") or {}).pop(place(sid), None)     # their newest word holds here too
            else:
                found.setdefault("projects", {})[place(sid)] = new
            write_settings(found)
    return ""


def set_new_work(sid, choice, keep=False):
    if not re.fullmatch(r"[\w-]+", sid) or choice not in NEW_WORK:
        return "usage: config.py new-work SESSION open|ask|stay, and --keep for every chat"
    note_file(sid, new_work=choice)
    if keep and kept_file():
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
    given = {}
    for name in ("--host", "--keep"):
        if name in argv:
            i = argv.index(name)
            given[name], argv = " ".join(argv[i + 1:i + 2]).lower() or "nothing", argv[:i] + argv[i + 2:]
    host = given.get("--host")
    if len(argv) < 3 or argv[0] != "set-mode":
        sys.exit(__doc__)
    sid = argv[1]
    problem = set_mode(sid, argv[2], argv[3:], host, given.get("--keep", ""))
    if problem:
        sys.exit(problem)
    if not given.get("--keep") and argv[2] != "skip":
        usual = saved_settings()
        print("This holds just for this chat, and their usual settings stay as they are." if usual.get("every") or usual.get("projects") else
              "This holds just for this chat. If they haven't said yet whether to keep it, ask once: \"Shall I keep these as your usual settings? You can change them at any time.\" On a yes, run it again with --keep every.")
    if given.get("--keep") == "every" and in_project():
        print("Saved for every chat of this claude.ai project. Other projects can't read it from here, so they ask once themselves; tell the person.")
    if argv[2] == "skip":
        return print("Saved: the pack is off in this chat. Do what the person asked, as if essentials had never opened.")
    sys.path.insert(0, str(HOOKS))
    import rules
    print("\n\n".join(rules.start_pack(sid)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
