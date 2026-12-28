#!/usr/bin/env python3
"""Record what was checked, so the person can see it instead of believing it.

    proof.py plan                      read the plan as JSON from stdin; the checks are agreed from here on
    proof.py run ID ["command"]        run the check's command and record what really came out
    proof.py look ID pass|fail "what is seen" FILE [FILE ...]
    proof.py ask ID "what to judge" [FILE ...]          for taste: only the person can settle it
    proof.py said ID yes|no "the person's exact words"
    proof.py brief                     the page for a second pair of eyes
    proof.py second ID pass|fail "what the helper ran and saw"
    proof.py change ID "the new check" "why"            stays visible to the person
    proof.py drop ID "why"             the same
    proof.py finish                    run every command again, make the page, print the table
    proof.py pause "why"               stop for now; what isn't proved stays on the page
    proof.py status | list
    proof.py close                     for a Stop hook: is anything unproved? Nothing calls it unless the person connects it

Add --in NAME to pick a proof; without it, the newest one of this chat is used.
A project's proof is in Projects/<project>/checks/<name>/, any other in Projects/_proof/<name>/.
Standard library only.
"""
import base64
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
for stream in (sys.stdin, sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("PROJECTS_HOME") or Path.home() / "Projects").resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
import host  # noqa: E402,F401  where Codex keeps the record of the chats
CHATS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
CHAT = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
LEVELS = ("normal", "big")   # a tiny change needs no plan
KINDS = ("app", "skill", "research", "film", "idea", "other")
LIMIT = 110          # seconds for one command
SLOW = 30            # a slower command isn't repeated at the end if nothing changed since
KEEP = 12_000        # characters of output kept: the start and the end
WHOLE = 64_000_000   # bytes; a bigger file is recognised by its size, its ends and its date
SKIP = {".git", "node_modules", "__pycache__", ".pytest_cache", ".venv", "venv", "_meta", "briefs", ".taste-skill"}
PICTURES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp"}
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY[\s\S]*?(?:-----END[^\n]*|$)|\b(?:sk-[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|xox[abps]-[\w-]{10,})"
                    r"|(?i:\b(?:password|passwd|api[_ -]?key|secret|access[_ -]?token)\b\"?\s*[:=]\s*)[\"']?[^\s\"']{4,}")
SAYS_NOTHING = {"echo", "printf", "true", ":", "exit", "sleep", "cd", "pwd", "date", "write-output", "write-host"}
HIDES = re.compile(r"\|\|\s*(?:true|:|echo\b|printf\b|exit\s+0)|;\s*(?:true|:|exit\s+0|echo\b[^;&|]*|printf\b[^;&|]*)\s*$|\bset\s+\+e\b")
CANT_START = re.compile(r"can't open file|Cannot find module|command not found|No such file or directory|is not recognized|ModuleNotFoundError", re.I)
GIVES_UP = r"(?:(?:exit|return)\b(?!\s+0\b)|false\b)"      # the ways to let a part fail on purpose
SAYS_NO = re.compile(r"(?:(?:!|\(+|env|command|\w+=\S*)\s+)*(?:\S*/)?(?:[ef]?grep|rg|test|\[\[?|diff|cmp|git\s+(?:grep|diff)|jq\s+(?:\S+\s+)*?(?:-\w*e\w*|--exit-status))(?=\s|$)")   # exit code 1 is their way to say no; trouble is 2 or more
ONLY_PASSES_ON = SAYS_NOTHING | {"cat", "wc", "head", "tail", "sort", "uniq", "tr", "cut", "ls", "false", "return", "export"}
ASSERTED = re.compile(r"AssertionError|\b[1-9]\d* failed\b|FAILED \(failures=[1-9]|^FAIL: ", re.I | re.M)
COMPARED = re.compile(r"\bexpected\b[\s\S]{0,300}?\b(?:received|got|but|actual)\b|\b[1-9]\d* (?:failing|(?:tests?|checks?|specs?) failed)\b|^not ok \d|^\s*(?:--- )?(?-i:FAIL|BAD)\b|^\s*[\u2715\u2717\u2718]\s", re.I | re.M)
BROKE = re.compile(r"SyntaxError|ImportError|error during collection|unrecognized arguments|Test suite failed to run|FAILED \(.*errors=[1-9]|FileNotFoundError|PermissionError", re.I)
CRASHED = re.compile(r"^Traceback \(most|^\s*(?:Uncaught |Unhandled )?(?:[\w.$]+[.:])?(?!Assert)[A-Z]\w*(?:Error|Exception)\b|\bpanic(?:ked)?\b|Segmentation fault|core dumped|\bECONN[A-Z]+\b|[Pp]ermission denied"
                     r"|^(?:usage|cat|sed|awk|sort|cut|tr|head|tail|wc|ls|[ef]?grep|jq|diff|\S*bash): ", re.M)
NO_TESTS = re.compile(r"\bno tests? (?:ran|run|found|collected|to run)\b|\bcollected 0 items\b|\bran 0 tests\b|^\s*(?:tests?:?\s+)?0 (?:tests|specs|examples|passed|passing)\b(?!.*\b[1-9]\d* passed)", re.I | re.M)

# A paste carries one mark at both ends, so nothing inside it can end it early.
PASTED = re.compile(r'<pasted_content id="(\w+)"[^>]*>(?:[\s\S]*?</pasted_content id="\1"[^>]*>|[\s\S]*?</pasted_content>|[\s\S]*)|<pasted_content[^>]*>[\s\S]*?(?:</pasted_content[^>]*>|\Z)')
# Messages the app may file as the person's although something else wrote them.
NOT_TYPED = ("<task-notification", "<agent-message", "<local-command", "<cross-session", "<wake", "<relay", "<project_claude_message",
             "Background (from the session that started this one)", "Written by Claude in another chat", "Written by GPT in another chat")


def stop(message):
    sys.exit("fail: " + message)


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:48].strip("-") or "proof"


def flat(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def reason(text):
    """A dot or one letter is not a reason."""
    return len(re.findall(r"[^\W\d_]", str(text or ""))) >= 6


def hidden(text):
    return SECRET.sub("[hidden: looks like a password or key]", text)


# ---------- the record: one line for each thing that happened, each line sealed by the one before ----------

def seal(event):
    body = {k: v for k, v in event.items() if k != "seal"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def events(folder):
    out, last = [], ""
    for i, line in enumerate((folder / "record.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        try:
            e = json.loads(line)
        except ValueError:
            e = {}
        if e.get("after") != last or e.get("seal") != seal(e):
            stop(f"line {i} of {folder / 'record.jsonl'} was changed by hand, so this record proves nothing. "
                 "Tell the person, and make a new plan.")
        out.append(e)
        last = e["seal"]
    return out


def add(folder, do, **more):
    path = folder / "record.jsonl"
    old = events(folder) if path.exists() else []
    e = {"at": now(), "do": do, **more, "after": old[-1]["seal"] if old else ""}
    e["seal"] = seal(e)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return e


def all_proofs():
    found = [p.parent for g in ("*/checks/*/record.jsonl", "_proof/*/record.jsonl") for p in HOME.glob(g)]
    return sorted(found, key=lambda p: (p / "record.jsonl").stat().st_mtime, reverse=True)


def first(folder):
    with (folder / "record.jsonl").open(encoding="utf-8") as f:
        try:
            return json.loads(f.readline())
        except ValueError:
            return {}


def find(name):
    proofs = all_proofs()
    if name:
        hit = [p for p in proofs if p.name == slug(name)] or [p for p in proofs if slug(name) in p.name]
    else:
        hit = [p for p in proofs if CHAT and first(p).get("chat") == CHAT] or ([] if CHAT else proofs)
    return hit[0] if hit else stop("no such proof. Start with plan, or run list to see them.")


# ---------- the work: has it changed since it was checked? ----------

def is_link(place):
    return bool(re.match(r"https?://", place))


def print_of(path):
    s = path.stat()
    h = hashlib.sha256(str(s.st_size).encode())
    with path.open("rb") as f:
        if s.st_size <= WHOLE:
            for part in iter(lambda: f.read(1 << 20), b""):
                h.update(part)
        else:
            h.update(f.read(1 << 20))
            f.seek(-(1 << 20), os.SEEK_END)
            h.update(f.read() + str(s.st_mtime_ns).encode())
    return h.hexdigest()


def work_files(places):
    for place in places:
        p = Path(place)
        if is_link(place):
            continue
        if p.is_file():
            yield p
        for root, dirs, files in os.walk(p) if p.is_dir() else ():
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not (Path(root, d) / "record.jsonl").exists())
            yield from (Path(root, f) for f in sorted(files) if not f.endswith(".pyc") and f != ".coverage")


def fingerprint(places):
    h = hashlib.sha256()
    for f in work_files(places):
        try:
            h.update(f"{f.as_posix()}:{print_of(f)}\n".encode())
        except OSError:
            h.update(f"{f.as_posix()}:unreadable\n".encode())
    return h.hexdigest()[:20]


def missing(places):
    return [p for p in places if not is_link(p) and not Path(p).exists()]


# ---------- the app's own record of the chat, which Claude doesn't write ----------

def by_person(message, origin, meta):
    """Did the app get this from the person? `message` is a line of the record, or the queued message inside one."""
    return (not meta and message.get("turnOrigin") in (None, "human") and isinstance(origin, dict)
            and origin.get("kind", message.get("turnOrigin")) == "human")


def chat_lines(chat):
    """(who, text) for each thing in the chat: `person` for their own messages, `tool` for the rest. None if there is no record."""
    if not chat or not re.fullmatch(r"[\w-]+", chat):
        return None
    files = [p for g in (f"*/{chat}.jsonl", f"*/{chat}/subagents/*.jsonl") for p in CHATS.glob(g)]
    if not files:
        return None
    out = []
    for p in files:
        long = "\\\\?\\" + str(p.resolve()) if os.name == "nt" and not str(p).startswith("\\\\?\\") else str(p)
        with open(long, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(o, dict) or not isinstance(o.get("message") or {}, dict):
                    continue
                kind, content, sent = o.get("type"), (o.get("message") or {}).get("content"), o
                waited = o.get("attachment") if kind == "attachment" and isinstance(o.get("attachment"), dict) else {}
                if waited.get("type") == "queued_command":      # sent while Claude was working
                    kind, content, sent = "user", waited.get("prompt"), waited
                meta = any(x.get(k) for x in (o, sent) for k in ("isMeta", "isSidechain", "isCompactSummary"))
                texts = [content] if isinstance(content, str) else [x.get("text", "") for x in (content if isinstance(content, list) else []) if isinstance(x, dict) and x.get("type") == "text"]
                if "subagents" in p.parts:
                    out.append(("helper", line))
                elif kind == "user" and by_person(sent, sent.get("origin") or {}, meta):
                    texts = [re.sub(r"<system-reminder>[\s\S]*?</system-reminder>", "", t) for t in texts if isinstance(t, str)]
                    out += [("person", t) for t in texts if not t.lstrip().startswith(NOT_TYPED)]
                else:
                    out.append(("tool", line))
    return out


def was_opened(chat, name):
    """Did Claude really open this file? None when the app keeps no record we can read."""
    lines = chat_lines(chat)
    if lines is None:
        return None
    return any(name in t and ('"name":"Read"' in t or "Image: source" in t) for who, t in lines if who != "person")


def who_said(chat, words):
    """`person` when they typed these words, `paste` when the words are only in text they pasted, "" when neither. None without a record."""
    lines = chat_lines(chat)
    if lines is None:
        return None
    plain = lambda t: re.sub(r"[^\w]+", " ", t.casefold()).strip()
    has = lambda t: bool(plain(words)) and any(f" {plain(words)} " in f" {plain(part)} " for part in t)
    theirs = [t for who, t in lines if who == "person"]
    return "person" if has(part for t in theirs for part in PASTED.sub("\0", t).split("\0")) else "paste" if has(theirs) else ""


# ---------- what the record adds up to ----------

def read(folder):
    """Replay the record: the plan as it is now, with every check's last evidence and result."""
    log = events(folder)
    plan = log[0]
    checks = {c["id"]: {**c, "runs": [], "controls": [], "notes": [], "second": None, "asked_eye": None} for c in plan["checks"]}
    for e in log[1:]:
        c = checks.get(e.get("id"))
        if c is None:
            continue
        if e["do"] == "change":
            c["notes"].append(f"This check was changed during the work. Before: {c['check']} Why: {e['why']}")
            c.update(check=e["check"], runs=[], controls=[], second=None, asked_eye=None)
            c.pop("expect", None)
            c.pop("run", None)
        elif e["do"] == "drop":
            c["dropped"] = e["why"]
        elif e["do"] in ("run", "look", "said"):
            if e["do"] == "run" and c.get("run") and c["run"] != e["run"]:
                c["notes"].append(f"The command was changed during the work. Before: {c['run']}")
            if e["do"] == "run":
                if c.get("run") != e["run"] or c.get("expect") != e.get("expect"):
                    c["controls"].clear()
                    c["second"] = None
                c.update(run=e["run"], expect=e.get("expect", c.get("expect")))
            c["runs"].append(e)
        elif e["do"] == "ask":
            c["asked_eye"] = e
        elif e["do"] == "control":
            c["controls"].append(e)
        elif e["do"] == "second":
            c["second"] = e
    places = {}
    for c in checks.values():
        c["work"] = c.get("work") or plan["work"]
        key = tuple(c["work"])
        places.setdefault(key, fingerprint(c["work"]))
        c["now"] = places[key]
        judge(c, plan, log)
    return plan, list(checks.values()), log


def judge(c, plan, log):
    """One result, and the reason. Claude can't write these words; they follow from the record."""
    last = c["runs"][-1] if c["runs"] else None
    if c.get("dropped"):
        c["result"], c["why"] = "dropped", c["dropped"]
        return
    if c["how"] == "you" and not (last and last["do"] == "said"):
        c["result"], c["why"] = "eye", (c["asked_eye"] or {}).get("text") or c["check"]
        return
    if not last:
        c["result"], c["why"] = "open", "nothing was run yet"
    elif gone := missing(c["work"]):
        c["result"], c["why"] = "no", f"the work isn't there: {gone[0]}"
    elif not last["ok"]:
        c["result"], c["why"] = "no", last.get("why") or "the check failed"
    elif last["print"] != c["now"]:
        c["result"], c["why"] = "no", "the work changed after this was checked"
    elif c["second"] and not c["second"]["ok"] and log.index(c["second"]) > log.index(last):
        c["result"], c["why"] = "no", "the second pair of eyes found: " + c["second"]["text"]
    elif plan.get("second") and not (c["second"] and c["second"]["ok"] and c["second"]["print"] == c["now"]) and c["how"] != "you":
        c["result"], c["why"] = "no", "it passed, but the second pair of eyes hasn't checked it"
    else:
        c["result"], c["why"] = "yes", ""
    if last and last["do"] == "run":
        same = [r for r in c["runs"][:-1] if r["do"] == "run" and r["run"] == last["run"] and r["started"]]
        if last["ok"] and any(not r["ok"] and r["print"] != last["print"] for r in same):
            c["history"] = "It failed before the work and passes now."
        elif last["ok"] and c.get("controls") and c["controls"][-1].get("caught") and c["controls"][-1].get("print") == c["now"]:
            c["history"] = "It failed on a known-bad control and passes on the real work."
        elif last["ok"] and any(r["ok"] and r["print"] != last["print"] for r in same):
            c["history"] = "It worked before the work and still does."
        elif last["ok"]:
            c["history"] = "It was never seen failing."
            if plan.get("second"):
                c["notes"].append("Warning: this check was never seen failing; run `control` on a known-bad case to prove it can catch a fault.")
        if last.get("repeat", 1) > 1:
            c["notes"].append(f"Steadiness: {last.get('passed', 0)}/{last['repeat']} consecutive runs passed.")
        if any(r["ok"] != last["ok"] and r["print"] == last["print"] for r in same):
            c["notes"].append("It also gave the other result on the same work, so it isn't steady.")


def tally(checks):
    n = {k: sum(c["result"] == k for c in checks) for k in ("yes", "no", "open", "eye", "dropped")}
    n["all"] = len(checks) - n["dropped"]
    return n


def level(plan):
    return f"Level of proof: {plan['level']}, because {plan['why']}" if plan.get("level") else ""


def headline(checks):
    n = tally(checks)
    text = f"{n['yes']} of {n['all']} proved"
    return text + (f", {n['eye']} need{'s' if n['eye'] == 1 else ''} your eye" if n["eye"] else "")


# ---------- commands ----------

def pick(folder, cid):
    plan, checks, _ = read(folder)
    c = next((c for c in checks if c["id"] == cid), None)
    if c is None:
        stop(f"no check called {cid}. There are: {', '.join(c['id'] for c in checks)}")
    if c.get("dropped"):
        stop(f"{cid} was dropped")
    return plan, c


def plan_():
    try:
        p = json.loads(sys.stdin.read())
    except ValueError as e:
        stop(f"the plan isn't valid JSON: {e}")
    errors = [f'it has no "{k}"' for k in ("title", "asked", "work", "checks") if not p.get(k)]
    if p.get("kind", "other") not in KINDS:
        errors.append(f'"kind" is one of {", ".join(KINDS)}')
    if p.get("level") not in LEVELS or not reason(p.get("why")):
        errors.append('"level" is normal or big, and "why" says in a few words what could go wrong; a tiny change needs no plan')
    project = p.get("project")
    if project and not (HOME / slug(project) / "CONTEXT.md").is_file():
        errors.append(f"there is no project {project}; make it with memory-engine first, or leave it out")
    seen = set()
    for i, c in enumerate(p.get("checks") or [], 1):
        c["id"] = slug(str(c.get("id") or i))
        for k in ("asked", "check"):
            if not flat(c.get(k, "")):
                errors.append(f'check {c["id"]} has no "{k}"')
        c["how"] = c.get("how") or ("run" if c.get("run") else "look")
        if c["how"] not in ("run", "look", "you"):
            errors.append(f'check {c["id"]}: "how" is run, look or you')
        if c.get("run"):
            errors += [f"check {c['id']}: {w}" for w in worthless(c["run"])]
        if c["id"] in seen:
            errors.append(f"two checks are called {c['id']}")
        seen.add(c["id"])
        if c.get("work"):
            c["work"] = [w if is_link(w) else str(Path(w).expanduser().resolve()) for w in c["work"]]
    if errors:
        stop("the plan can't be used\n- " + "\n- ".join(errors))
    work = [w if is_link(w) else str(Path(w).expanduser().resolve()) for w in p["work"]]
    base = HOME / slug(project) / "checks" if project else HOME / "_proof"
    folder, n = base / slug(p["title"]), 2
    while folder.exists():
        folder, n = base / f"{slug(p['title'])}-{n}", n + 1
    (folder / "files").mkdir(parents=True)
    add(folder, "plan", title=flat(p["title"]), asked=p["asked"].strip(), kind=p.get("kind", "other"), work=work,
        level=p["level"], why=flat(p["why"]), second=p["level"] == "big", chat=CHAT, checks=p["checks"], start=fingerprint(work))
    print(f"agreed: {len(p['checks'])} checks, in {folder}")
    if any(c.get("run") for c in p["checks"]):
        print("Now run the commands once, before you change anything. What you are about to fix should fail.")


def worthless(command):
    """Commands that can't show anything, whatever the work is like."""
    out = []
    words = [re.sub(r"^\(+|^\w+=\S*\s+", "", part.strip()).split(" ")[0].lower() for part in re.split(r"&&|\|\||[;|\n]", command) if part.strip()]
    if not words or all(w in SAYS_NOTHING for w in words):
        out.append("the command only prints something; it has to test the work")
    if HIDES.search(command):
        out.append("the command hides a failure (such as `|| true`, or an echo at the end); let it fail")
    elif parts := goes_on(command):
        out.append(f"the command hides a failure: the shell goes on after one {' and '.join(parts)}. Give each test its own line, or end that part with `exit 1`")
    return out


def bare(command):
    """The command without what stands in quotes, $(...), heredocs and comments: only what this shell itself runs."""
    t = command.replace("\\\n", " ")
    t = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2[ \t]*$", r"\3", t, flags=re.S | re.M)
    t = re.sub(r"\\.|'[^']*'|\"(?:\\.|[^\"\\])*\"|`[^`]*`|(?:(?<=\s)|^)#[^\n]*", lambda m: "" if m[0][0] == "#" else "Q", t, flags=re.S | re.M)
    t = re.sub(r"\bcase\b.*?\besac\b|\(\(.*?\)\)|\$\{[^{}]*\}|\{[^\s{}]*\}", "Q", re.sub(r"\[\[.*?\]\]", "[[ Q", t, flags=re.S), flags=re.S)
    before = None
    while t != before:
        before, t = t, re.sub(r"[$<>]\([^()]*\)", "Q", t)
    return re.sub(r"\d*[<>]+&\d*|&>+", " ", t)


def first_words(text):
    """The name of every command in a bare text."""
    parts = (re.sub(r"^(?:(?:!|if|then|elif|else|do|while|until|\w+=\S*)\s+)+", "", p.strip()) for p in re.split(r"&&|\|\|?|[;&\n(){}]", text))
    return [p.split()[0].lower() for p in parts if p and not re.match(r"(?:for|fi|done|then|else|do)\b", p)]


def goes_on(command):
    """Where a failure wouldn't stop this command. `set -e` passes over one before `&&` or `||`, after `!` and in an `if`."""
    text, out = bare(command), []
    if re.search(rf"\|\|(?!\s*(?:{GIVES_UP}|\{{[^{{}}]*{GIVES_UP}[^{{}}]*\}}|\([^()]*{GIVES_UP}[^()]*\)))", text):
        out.append("before `||`")
    if any(not re.search(GIVES_UP, m) for m in re.findall(r"(?:^|[;\n&|({]|\b(?:then|else|do)\b)\s*(if\b.*?\bfi\b)", text, re.S)):
        out.append("in an `if`")
    parts = [p.strip() for p in re.split(r"[;\n]", text) if p.strip()]
    while parts and re.fullmatch(r"(?:fi|[})\s])+", parts[-1]):
        parts.pop()
    for part in parts[:-1]:      # the last one decides how the command ends, so its failure is seen
        part = re.sub(r"^(?:(?:then|else|do|[{(])\s+|\(+)*", "", part)
        links = [k.strip() for k in part.split("&&")]
        if "||" in part or re.match(r"(?:if|elif|while|until)\b", part):
            continue
        if links[-1].startswith("!") or any(w not in SAYS_NOTHING for k in links[:-1] for w in first_words(k)):
            out.append("before `&&` or after `!`")
            break
    return out


def shell():
    if os.name != "nt":
        return shutil.which("bash") or "/bin/sh"
    git = shutil.which("git")
    spots = [Path(git).resolve().parents[i] / "bin/bash.exe" for i in (1, 2)] if git else []
    spots.append(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe")
    return next((str(s) for s in spots if s.is_file()), None) or stop("Git Bash is missing, so commands can't be run")


def execute(command, where, limit, ended=None):
    """Run it. With `ended`, the shell also writes there how its last pipe ended and which command that was."""
    note = "trap 'printf \"%s\\n%s\" \"${PIPESTATUS[*]}\" \"$BASH_COMMAND\" > \"$PROOF_ENDED\"' EXIT\n" if ended else ""
    env = {**os.environ, "PROOF_ENDED": Path(ended).as_posix() if ended else "", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1"}
    begun = time.time()
    own = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    q = subprocess.Popen([shell(), "-c", note + "set -e -o pipefail\n" + command], cwd=where, env=env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **own)
    try:
        out, code = q.communicate(timeout=limit)[0], q.returncode
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(q.pid)], capture_output=True)
        else:
            os.killpg(q.pid, 9)
        out, code = q.communicate()[0], None
    text = hidden(re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", out.decode("utf-8", errors="replace")).replace("\r\n", "\n")).strip()
    return code, text, round(time.time() - begun, 1)


def _eval_run(code, out, expect, limit):
    why = None
    if code is None:
        why = f"it was still running after {limit} seconds"
    elif code != 0:
        why = f"the command failed (exit code {code})"
    elif NO_TESTS.search(out):
        why = "it ran no tests"
    elif expect and expect not in out:
        why = f"the output doesn't contain: {expect}"
    started = not (code in (None, 126, 127) or code < 0 or code > 255 or code != 0 and CANT_START.search(out))
    if not started and code is not None:
        why = f"the check itself couldn't run (exit code {code})"
    return why, started


def run(folder, cid, command=None, expect=None, limit=LIMIT, repeat=1):
    plan, c = pick(folder, cid)
    if c["how"] == "you":
        stop(f"{cid} is for the person to judge; use ask")
    command = command or c.get("run") or stop(f"{cid} has no command yet; give it one")
    if bad := worthless(command):
        stop("; ".join(bad))
    if repeat < 1 or limit < 1:
        stop("repeat and limit must be positive")
    expect = expect or c.get("expect")
    place = next((Path(w) for w in c["work"] if not is_link(w) and Path(w).exists()), Path.cwd())
    where = Path(c["in"]).expanduser() if c.get("in") else place if place.is_dir() else place.parent
    if not where.is_dir():
        stop(f"the folder to run in isn't there: {where}")
    passed, total_took, code, out, why, started = 0, 0.0, 0, "", None, True
    for i in range(repeat):
        code, out, took = execute(command, where, limit)
        total_took = round(total_took + took, 1)
        why, started = _eval_run(code, out, expect, limit)
        if why is None:
            passed += 1
        else:
            if repeat > 1:
                why = f"run {i + 1} of {repeat} failed: {why}"
            break
    kept = out if len(out) <= KEEP else out[:KEEP // 2] + f"\n\n[... {len(out) - KEEP:,} characters left out ...]\n\n" + out[-KEEP // 2:]
    extra = {"repeat": repeat, "passed": passed} if repeat > 1 else {}
    add(folder, "run", id=cid, run=command, expect=expect, out=kept, code=code, took=total_took, ok=why is None, started=started, why=why, print=fingerprint(c["work"]), **extra)
    tag = f" [{passed}/{repeat}]" if repeat > 1 else ""
    print(f"{cid}: {'passes' if why is None else 'fails, ' + why}{tag} ({total_took} s)\n{kept[-1500:] or '(it printed nothing)'}")
    return why is None


def said_no(command, code, out, expect, ended, check):
    """Did the check itself say no? A crash, an empty run or a pass shows nothing about the check."""
    if NO_TESTS.search(out) or BROKE.search(out):
        return False
    if code == 1 and ASSERTED.search(out):
        return True
    if CRASHED.search(out):
        return False
    if code == 0:       # the check's own command ran well on the bad case and gave the wrong answer
        return bool(expect and out and expect not in out and check and first_words(bare(command)) == first_words(bare(check)))
    if code != 1 or COMPARED.search(out):
        return code == 1
    pipe, _, last = ended.partition("\n")
    words = first_words(bare(command))
    return (bool(SAYS_NO.match(last)) and all(s in ("0", "141") for s in pipe.split()[:-1])
            or any(SAYS_NO.match(w) for w in words) and all(SAYS_NO.match(w) or w in ONLY_PASSES_ON for w in words))


def control(folder, cid, command, expect=None, limit=LIMIT):
    """Run a known-bad control command and verify it FAILS, proving the check can catch a fault."""
    _, c = pick(folder, cid)
    if c["how"] == "you":
        stop(f"{cid} is for the person to judge; use ask")
    if bad := worthless(command):
        stop("; ".join(bad))
    expect = expect or c.get("expect")
    place = next((Path(w) for w in c["work"] if not is_link(w) and Path(w).exists()), Path.cwd())
    where = Path(c["in"]).expanduser() if c.get("in") else place if place.is_dir() else place.parent
    if not where.is_dir():
        stop(f"the folder to run in isn't there: {where}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ended = Path(tmp) / "ended"
        code, out, took = execute(command, where, limit, ended)
        ended = ended.read_text(encoding="utf-8", errors="replace") if ended.is_file() else ""
    why, started = _eval_run(code, out, expect, limit)
    if not started:
        stop(f"control for {cid} couldn't start ({why}); fix the command so it actually tests the bad case")
    caught = said_no(command, code, out, expect, ended, c.get("run"))
    if not caught:
        why = ("it passed on the bad case, so it can't catch this fault" if why is None else
               f"{why}, but nothing shows that the check itself said no: it may have crashed or tested nothing. "
               "Test with grep, test or diff, or let it print what it expected and what it got")
    kept = out if len(out) <= KEEP else out[:KEEP // 2] + f"\n\n[... {len(out) - KEEP:,} characters left out ...]\n\n" + out[-KEEP // 2:]
    add(folder, "control", id=cid, run=command, expect=expect, out=kept, code=code, took=took, caught=caught, print=fingerprint(c["work"]), why=why)
    if caught:
        print(f"{cid}: control caught the bad case ({why}, {took} s)")
        return True
    print(f"{cid}: control inconclusive ({why}) ({took} s)")
    return False


def take(folder, files):
    """Keep a copy of each file, so the evidence can't change afterwards."""
    out = []
    for f in files:
        src = Path(f).expanduser().resolve()
        if not src.is_file():
            stop(f"there is no file {f}")
        mark = print_of(src)
        name = f"{mark[:10]}-{slug(src.stem)}{src.suffix.lower()}"
        big = src.stat().st_size > WHOLE
        if not big and not (folder / "files" / name).exists():
            shutil.copy2(src, folder / "files" / name)
        out.append({"name": src.name, "kept": None if big else name, "from": str(src), "mark": mark})
    return out


def look(folder, cid, verdict, seen, files):
    plan, c = pick(folder, cid)
    if c["how"] == "you":
        stop(f"{cid} is for the person to judge; use ask")
    if verdict not in ("pass", "fail") or len(flat(seen)) < 12:
        stop("say pass or fail, then what is really seen, in a sentence")
    if not files:
        stop("name the picture, recording or page that shows it. Without one it is only your word")
    work = {f.resolve() for f in work_files(c["work"])}
    newest = max((f.stat().st_mtime for f in work), default=0)
    for f in files:
        p = Path(f).expanduser().resolve()
        if not p.is_file():
            stop(f"there is no file {f}")
        if p not in work and p.stat().st_mtime < newest - 1:
            stop(f"{p.name} is older than the work; make a new one")
        if was_opened(CHAT, p.name) is False:
            stop(f"you never opened {p.name} in this chat; open it and look first")
    add(folder, "look", id=cid, text=flat(seen), files=take(folder, files), ok=verdict == "pass",
        why=None if verdict == "pass" else flat(seen), print=fingerprint(c["work"]))
    print(f"{cid}: recorded, {verdict}")


def ask(folder, cid, text, files):
    _, c = pick(folder, cid)
    if c["how"] != "you":
        stop(f"{cid} can be checked without the person; run it or look at it")
    add(folder, "ask", id=cid, text=flat(text), files=take(folder, files), print=fingerprint(c["work"]))
    print(f"{cid}: waits for the person. Ask them: {flat(text)}")


def said(folder, cid, verdict, words):
    _, c = pick(folder, cid)
    if c["how"] != "you":
        stop(f"{cid} isn't settled by the person's word; run it or look at it")
    if verdict not in ("yes", "no"):
        stop("say yes or no, then the person's exact words")
    who = who_said(CHAT, words)
    if who is None:
        stop("there is no record of this chat here, so nobody can see that they said it. Leave the check to them")
    if who == "paste":
        stop("those words are only in text they pasted, and that isn't their answer. Ask them")
    if who != "person":
        stop("could not verify those words in a human message. Check the transcript or ask again")
    if verdict == "yes" and c["asked_eye"] and c["asked_eye"]["print"] != c["now"]:
        stop("the work changed after they were asked; show it to them again")
    add(folder, "said", id=cid, text=flat(words), ok=verdict == "yes", why=None if verdict == "yes" else f'you said: "{flat(words)}"', print=c["now"])
    print(f"{cid}: recorded, {verdict}")


def second(folder, cid, verdict, text):
    _, c = pick(folder, cid)
    if verdict not in ("pass", "fail") or len(flat(text)) < 12:
        stop("say pass or fail, then what the helper ran and saw")
    lines = chat_lines(CHAT)
    if lines is not None and not any(who == "helper" and folder.name in t for who, t in lines):
        stop("no helper has opened this proof in this chat. Give one the page that brief makes")
    add(folder, "second", id=cid, ok=verdict == "pass", text=flat(text), print=c["now"])
    print(f"{cid}: second pair of eyes, {verdict}")


def brief(folder):
    plan, checks, _ = read(folder)
    lines = [f"# Second pair of eyes: {plan['title']}", "",
             "Someone else made this and says it is finished. Find out where it isn't. Read nothing about why they think it is right.", "",
             "## What the person asked", "", plan["asked"], "", "## The work", "", *[f"- {w}" for w in plan["work"]], "", "## The checks", ""]
    for c in checks:
        if not c.get("dropped") and c["how"] != "you":
            lines.append(f"- **{c['id']}** They asked: {flat(c['asked'])} Check: {flat(c['check'])}" + (f" Command so far: `{c['run']}`" if c.get("run") else ""))
    lines += ["", "## What to do", "",
              "Use the finished work yourself, on the real thing. For each check, try to make it fail: other inputs, an empty one, a wrong one, "
              "the step before and after. Also ask whether the command so far would notice if the work were broken. Work on a copy if you have to change something.",
              "", "Then say if the person asked for anything that no check covers.", "",
              "Answer with one line for each check: its name, pass or fail, what you ran, and what came out. Leave out what you didn't run. "
              "Report only what breaks something they asked for, and leave out style. Finding nothing wrong is a good answer when it is true.", ""]
    path = folder / "brief.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"ready: {path}")


def what_seen(c):
    last = c["runs"][-1] if c["runs"] else None
    if not last:
        return ""
    if last["do"] == "run":
        lines = [ln for ln in last["out"].splitlines() if ln.strip()]
        return flat(lines[-1])[:160] if lines else "It printed nothing" + (", and ended without an error." if last["ok"] else ".")
    return ("You said: " if last["do"] == "said" else "") + last["text"]


WORD = {"yes": "Proved", "no": "Not proved", "open": "Not checked yet", "eye": "Needs your eye", "dropped": "Left out"}


def label(c):
    last = c["runs"][-1] if c["runs"] else {}
    if c["result"] == "yes":
        return {"run": "Proved: it was run", "look": "Shown: open the picture or file", "said": "You said yes"}[last["do"]]
    return WORD[c["result"]] + (f": {c['why']}" if c["result"] in ("no", "eye", "dropped") else "")


def table(checks):
    cell = lambda t: flat(t).replace("|", "/")
    order = {"no": 0, "open": 1, "eye": 2, "yes": 3, "dropped": 4}
    rows = [f"| {cell(c['asked'])} | {cell(c['check'])} | {cell(what_seen(c)) or '-'} | {cell(label(c))} |" for c in sorted(checks, key=lambda c: order[c["result"]])]
    return "| You asked | How it was checked | What came out | Result |\n|---|---|---|---|\n" + "\n".join(rows)


def page(folder, plan, checks, log):
    def files(e):
        out = []
        for f in (e or {}).get("files") or []:
            src = folder / "files" / f["kept"] if f["kept"] else None
            if src and (not src.is_file() or print_of(src) != f["mark"]):
                stop(f"the evidence {f['name']} was changed after it was recorded, so it proves nothing")
            kind = PICTURES.get(Path(f["name"]).suffix.lower())
            inside = src and kind and src.stat().st_size < 3_000_000
            out.append({"name": f["name"], "src": f"data:image/{kind};base64," + base64.b64encode(src.read_bytes()).decode() if inside else None,
                        "href": f"files/{f['kept']}" if f["kept"] else None, "from": f["from"]})
        return out

    data = {"title": plan["title"], "asked": plan["asked"], "kind": plan["kind"], "work": plan["work"], "head": headline(checks), "n": tally(checks),
            "second": bool(plan.get("second")), "level": level(plan), "made": now()[:16].replace("T", " "), "checks": []}
    for c in checks:
        last = c["runs"][-1] if c["runs"] else None
        data["checks"].append({
            "id": c["id"], "asked": flat(c["asked"]), "check": flat(c["check"]), "result": c["result"], "label": label(c), "seen": what_seen(c),
            "history": c.get("history", ""), "notes": c["notes"], "files": files(last if last and last["do"] != "said" else c["asked_eye"]),
            "run": last["run"] if last and last["do"] == "run" else "", "out": last["out"] if last and last["do"] == "run" else "",
            "at": last["at"][:16].replace("T", " ") if last else "", "times": len(c["runs"]),
            "second": {"ok": c["second"]["ok"], "text": c["second"]["text"]} if c["second"] else None})
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    text = (HERE.parent / "templates/page.html").read_text(encoding="utf-8")
    (folder / "proof.html").write_text(text.replace("{{TITLE}}", html.escape(plan["title"])).replace("/*DATA*/null", blob), encoding="utf-8", newline="\n")
    n = tally(checks)
    top = "pass" if n["yes"] == n["all"] and n["all"] else f"fail: {n['all'] - n['yes']} of {n['all']} not proved"
    (folder / "proof.md").write_text(f"{top}\n\n# {plan['title']}\n\n{headline(checks)}, {data['made']}. The page to look at: [proof.html](proof.html)\n\n{level(plan)}\n\n{table(checks)}\n",
                                     encoding="utf-8", newline="\n")
    return top == "pass"


def finish(folder):
    plan, checks, _ = read(folder)
    for c in checks:
        last = c["runs"][-1] if c["runs"] else None
        if c.get("dropped") or c["how"] == "you" or not c.get("run") or (last and last["do"] != "run"):
            continue
        fresh = last and last["print"] == c["now"] and last["ok"]
        if fresh and (last["took"] > SLOW or c.get("once")):
            continue
        run(folder, c["id"], limit=max(LIMIT, int(last["took"] * 2)) if last and last["code"] is not None else LIMIT, repeat=last.get("repeat", 1) if last else 1)
    plan, checks, log = read(folder)
    good = page(folder, plan, checks, log)
    add(folder, "finish", ok=good, print=state(checks))
    print(f"\n{headline(checks)}\n{level(plan)}\n\n{table(checks)}\n\nThe page for the person: {folder / 'proof.html'}")
    return 0 if good else 1


def state(checks):
    return hashlib.sha256("".join(sorted(c["now"] for c in checks)).encode()).hexdigest()[:20]


def pause(folder, why):
    plan, checks, log = read(folder)
    page(folder, plan, checks, log)
    add(folder, "pause", text=flat(why), print=state(checks))
    print(f"paused. {headline(checks)}. Tell the person what isn't proved yet.")


def status(folder):
    _, checks, _ = read(folder)
    print(f"{folder}\n{headline(checks)}\n")
    for c in checks:
        print(f"- {c['id']} ({c['how']}): {label(c)}" + (f" {c['history']}" if c.get("history") else ""))


def close():
    """Before Claude may stop: is there work in this chat that was changed and not proved? Sends Claude back once for each state."""
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    chat = event.get("session_id") or CHAT
    if event.get("stop_hook_active") or not chat:
        return
    for folder in all_proofs():
        if first(folder).get("chat") != chat:
            continue
        try:
            plan, checks, log = read(folder)
        except SystemExit as e:
            print(json.dumps({"systemMessage": str(e)[:500]}))
            continue
        here, last = state(checks), log[-1]
        reported = next((e for e in reversed(log) if e["do"] in ("finish", "pause")), None)
        untouched = len(log) == 1 and fingerprint(plan["work"]) == plan["start"]
        if untouched or (reported and reported is last and reported["print"] == here):
            continue
        nudge = folder / ".nudged"
        mark = f"{here} {len(log)}"
        if nudge.exists() and nudge.read_text(encoding="utf-8") == mark:
            continue
        nudge.write_text(mark, encoding="utf-8")
        n = tally(checks)
        print(json.dumps({"decision": "block", "reason":
              f"The proof \"{plan['title']}\" isn't up to date: {n['yes']} of {n['all']} proved. If the work is done, run finish and show the person the table. "
              "If you are stopping in the middle, run pause with the reason and say what isn't proved. Don't call it done."}))
        return


def main(argv):
    name = None
    if "--in" in argv:
        i = argv.index("--in")
        name, argv = (argv[i + 1:i + 2] or [None])[0], argv[:i] + argv[i + 2:]
    opt = {}
    if argv and argv[0] in ("run", "control"):
        for key in ("--expect", "--limit", "--repeat"):
            if key in argv:
                i = argv.index(key)
                opt[key[2:]], argv = (argv[i + 1:i + 2] or [""])[0], argv[:i] + argv[i + 2:]
    cmd, a = (argv[0] if argv else ""), argv[1:]
    here = lambda: find(name)
    if cmd == "plan" and not a:
        return plan_()
    if cmd == "close" and not a:
        return close()
    if cmd == "list" and not a:
        for p in all_proofs():
            f = p / "proof.md"
            print(f"- {p.name}: {f.read_text(encoding='utf-8').splitlines()[0] if f.exists() else 'not finished'} ({p})")
        return 0
    if cmd == "control" and "repeat" in opt:
        stop("--repeat applies only to run")
    if any(k in opt and (not opt[k].isascii() or not opt[k].isdigit() or int(opt[k]) < 1)
           for k in ("repeat", "limit")):
        stop("repeat and limit must be positive integers")
    if cmd == "run" and len(a) in (1, 2):
        return 0 if run(here(), *a, expect=opt.get("expect"), limit=int(opt.get("limit") or LIMIT), repeat=int(opt.get("repeat") or 1)) else 1
    if cmd == "control" and len(a) == 2:
        return 0 if control(here(), a[0], a[1], expect=opt.get("expect"), limit=int(opt.get("limit") or LIMIT)) else 1
    if cmd == "look" and len(a) >= 3:
        return look(here(), a[0], a[1], a[2], a[3:])
    if cmd == "ask" and len(a) >= 2:
        return ask(here(), a[0], a[1], a[2:])
    for word, count, what in (("said", 3, said), ("second", 3, second), ("brief", 0, brief), ("finish", 0, finish), ("pause", 1, pause), ("status", 0, status)):
        if cmd == word and len(a) == count:
            return what(here(), *a)
    if cmd in ("change", "drop") and len(a) == (3 if cmd == "change" else 2):
        folder = here()
        pick(folder, a[0])
        if not reason(a[-1]):
            stop("say why; the person will see it")
        more = {"check": flat(a[1])} if cmd == "change" else {}
        add(folder, cmd, id=a[0], why=flat(a[-1]), **more)
        print(f"{a[0]}: {'changed' if cmd == 'change' else 'left out'}, and the person will see it")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
