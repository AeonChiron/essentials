#!/usr/bin/env python3
"""The memory of a project, kept in plain files.

    memory.py list                                 every project and its next step
    memory.py new "Project name"                   make the folder
    memory.py start PROJECT                        the short brief: what always holds, what is next, where the rest is
    memory.py start PROJECT THREAD                 the same for one thread: only its own page and steps
    memory.py thread PROJECT "Title" "what it covers"   make the page of a thread, one for each aspect
    memory.py look PROJECT words                   the lines that answer you, and where they are
    memory.py brief PROJECT STEP                   put one ready step on one page
    memory.py recheck PROJECT STEP pass|fail "what you saw"
    memory.py topic PROJECT area/subject "what it covers"
    memory.py request PROJECT "part" "what they want" ["their words"]   log one thing the person asked for
    memory.py requests PROJECT [part]              everything they asked for, and whether it was met
    memory.py settle PROJECT ID done FILE ["words in that file that show it"]
    memory.py settle PROJECT ID not-met|dropped|open "why"
    memory.py check PROJECT                        save: rebuild the indexes, report every problem
    memory.py open                                 runs by itself when the skill opens
    memory.py close                                runs by itself before Claude may finish

Projects live in ~/Projects, or in the folder named by ESSENTIALS_PROJECTS_DIR. Standard library only.
"""
import contextlib
import datetime
import difflib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parents[3] / "hooks"))      # not resolve(): this folder can be a link to another drive
from config import PROJECTS, log_error  # noqa: E402

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        log_error("memory.py: output")

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
HOME = PROJECTS.resolve()
TODAY = datetime.date.today().isoformat()
DATE = r"\d{4}-\d\d-\d\d"
START_LIMIT = 5_000    # characters, about 1,250 tokens: a glossary, not the whole memory
CLIP, MAX_CLIPPED = 72, 16   # a fact shown only by its first words, and how many of them
LONG_NOTE = 6_000      # about 1,500 tokens; past that it is more than one answer
BRIEF_LIMIT = 12_000   # characters, about 3,000 tokens; ICM allows a whole step 8,000 tokens
WHOLE_FILE = 3_000     # a longer file must be named with its section
MAX_FACTS, MAX_NOTES = 40, 12
PROOF_FROM = "2026-12-26"   # steps finished earlier keep the proof they have
QUOTE_FROM = "2026-12-27"   # from here on, a fact from the person carries their words
TYPES = ("goal", "time", "bottleneck", "preference", "decision", "constraint", "fact")
TEXT_FILES = (".md", ".txt", ".json", ".csv", ".env", ".html", ".py", ".js", ".ts", ".yaml", ".yml", ".toml", ".ini", ".srt")
FACT = re.compile(rf"- \[[a-z]+\] (.+) \((said|observed|assumed), as of ({DATE})\)\s*$")
REQUEST = re.compile(rf"- (r\d+) \[(open|done|not met|dropped)\] (.+) \(({DATE})\)$")
A_TEST = re.compile(r"(?:^|[/_.-])(?:tests?|spec)(?:[/_.-]|$)|/checks/scripts/", re.I)
CODE = (".py", ".js", ".mjs", ".ts", ".tsx", ".sh", ".ps1", ".rb", ".go", ".rs", ".java", ".php")
REQUESTS_SHOWN = 8     # how many unmet requests the brief names
LESSON = re.compile(rf"^## \[({DATE})\] (\w+) \| (.+)$", re.M)
SECRETS = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY", "a private key"),
    (r"\b(sk-[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|xox[abps]-[\w-]{10,})", "an access key"),
    (r"(?i)\bpassword\s*[:=]\s*\S{4,}", "a password"),
    (r"(?i)\b(?:api[_ -]?key|secret|access[_ -]?token)\s*[:=]\s*[\"']?[\w-]{16,}", "an access key"),
    (r"(?i)\b(?:SIN|SSN)\b\W{0,3}\d{3}[ -]?\d{2,3}[ -]?\d{3,4}\b", "an ID number"),
]


# ---------- small helpers ----------

def slugify(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50].strip("-")


def read(path):
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_new(path, text):
    if not path.exists():
        write(path, text)


def field(text, name):
    head = text[3:text.find("\n---", 3)] if text.startswith("---") else ""
    m = re.search(rf"^{name}:[ \t]*(.+)$", head, re.M)
    return m[1].strip().strip("\"'") if m else ""


def tool(script, *args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(HERE / script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", env=env)


def find(arg):
    for p in (Path(arg), HOME / arg, HOME / slugify(arg)):
        if (p / "CONTEXT.md").is_file():
            return p.resolve()
    sys.exit(f"fail: no such project: {arg}. Run list to see them.")


def load_steps(folder):
    try:
        return json.loads(read(folder / "steps.json")).get("steps", [])
    except (ValueError, AttributeError):
        return []


def save_steps(folder, steps):
    write(folder / "steps.json", json.dumps({"steps": steps}, indent=2, ensure_ascii=False) + "\n")


def section(text, name):
    return re.split(r"^## ", text.split(f"## {name}", 1)[1], maxsplit=1, flags=re.M)[0] if f"## {name}" in text else ""


def facts(folder):
    return [ln for ln in section(read(folder / "CONTEXT.md"), "Profile").splitlines() if ln.startswith("- ")]


def lessons(folder):
    text = read(folder / "lessons.md")
    marks = list(LESSON.finditer(text))
    out = []
    for i, m in enumerate(marks):
        body = text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)]
        parts = dict(re.findall(r"^- (Happened|Cause|Check|When|Answer):[ \t]*(.+)$", body, re.M))
        out.append({"date": m[1], "state": m[2], "rule": m[3].strip(), **parts})
    return out


def requests(folder):
    """Everything the person asked to have better, and the lines that can't be read. Saving writes only what was read, so nothing may be saved while there is such a line."""
    out, bad, part = [], [], ""
    for ln in read(folder / "requests.md").splitlines():
        m = REQUEST.match(ln)
        if ln.startswith("## "):
            part = ln[3:].strip()
        elif m:
            out.append({"id": m[1], "state": m[2], "want": m[3], "date": m[4], "part": part, "more": []})
        elif ln.startswith("  - ") and out:
            out[-1]["more"].append(ln[4:])
        elif ln.strip() and (part or ln.startswith("- ")):      # above the first part stands only the introduction
            bad.append(ln)
    return out, bad


def requests_to_change(folder):
    items, bad = requests(folder)
    if bad:
        sys.exit(f"fail: requests.md has a line that can't be read: {bad[0][:80]}")
    return items


def save_requests(folder, items):
    lines = ["# What was asked for", "", "Everything the person wants better, changed or fixed, and whether it was met. Written by memory-engine's `request` and `settle`."]
    for part in dict.fromkeys(r["part"] for r in items):
        lines += ["", f"## {part}", ""]
        for r in items:
            if r["part"] == part:
                lines += [f"- {r['id']} [{r['state']}] {r['want']} ({r['date']})", *[f"  - {m}" for m in r["more"]]]
    write(folder / "requests.md", "\n".join(lines) + "\n")


def not_shown(where, words):
    """Why this file doesn't show that a request was met; empty when it does."""
    path = Path(where).expanduser()
    path = path if path.is_absolute() else HOME / path
    if not path.is_file():
        return f"{where} does not exist"
    if path.name in ("requests.md", "log.md", "steps.json"):
        return f"{where} only says so; name the file where the change can be seen"
    if path.suffix.lower() in CODE and A_TEST.search(path.as_posix()):
        return f"{where} is a test, not its result; name the file where what came out is kept"
    flat = lambda t: re.sub(r"\s+", " ", t).strip().casefold()
    text = read(path)
    first = text.lstrip().split("\n", 1)[0].lower()
    if first.startswith("fail"):
        return f"{where} says {first[:60]}"
    if words and len(re.findall(r"\w+", words)) < 3:
        return f"\"{words}\" is too little to show it; quote at least three words of {where}"
    if words:
        return "" if flat(words) in flat(text) else f"{where} no longer says: {clip(words, 60)}"
    return "" if re.match(r"pass\b", first) else f"{where} is not a check that says pass; add the words in it that show the change"


def notes(folder):
    lib = folder / "library"
    return [p for p in sorted(lib.rglob("*.md")) if p.name not in ("_index.md", "CONTEXT.md")] if lib.is_dir() else []


def dependents(steps, sid):
    """Every step that rests on this one, directly or not."""
    found, grew = set(), True
    while grew:
        more = {s["id"] for s in steps if set(s.get("depends_on", [])) & (found | {sid})} - found
        found |= more
        grew = bool(more)
    return found


def to_recheck(steps):
    """Finished before today: longest unchecked first, then the ones most other work rests on."""
    old = [s for s in steps if s.get("done") and (s.get("done_on") or "") < TODAY and s.get("rechecked_on") != TODAY]
    return sorted(old, key=lambda s: (s.get("rechecked_on") or "", -len(dependents(steps, s["id"]))))


def reindex(folder=None):
    if folder and (folder / "library").is_dir():
        dirs = [folder / "library", *[d for d in (folder / "library").rglob("*") if d.is_dir()]]
        tool("icm/index.py", *dirs)
    tool("icm/index.py", HOME)


# ---------- commands ----------

def new(name, extra=None):
    slug = slugify(name)
    if not slug:
        sys.exit("fail: give the project a name with letters or numbers")
    target = HOME / slug
    if target.exists():
        sys.exit(f"fail: {target} already exists. Continue that project, or choose another name.")
    write_new(HOME / "AGENTS.md", read(TEMPLATES / "AGENTS.md"))
    write_new(HOME / "CLAUDE.md", "@AGENTS.md\n")
    for base in filter(None, [extra, TEMPLATES / "project"]):   # extra comes first, so its files win
        for src in sorted(Path(base).rglob("*")):
            if src.is_file():
                write_new(target / src.relative_to(base), read(src).replace("{DATE}", TODAY).replace("{NAME}", name.strip()))
    complete(target)
    reindex(target)
    print(f"made: {target}")
    for p in sorted(target.rglob("*")):
        rel = p.relative_to(target)
        print("  " * len(rel.parts) + p.name + ("/" if p.is_dir() else ""))


def complete(folder):
    """Give an older project the parts it does not have yet."""
    write_new(folder / "lessons.md", read(TEMPLATES / "lessons.md"))
    (folder / "sources/raw").mkdir(parents=True, exist_ok=True)
    for d in ("briefs", "checks", "library", "sources"):
        write_new(folder / d / "CONTEXT.md", read(TEMPLATES / "project" / d / "CONTEXT.md"))


def list_projects():
    records = sorted(HOME.glob("*/CONTEXT.md")) if HOME.exists() else []
    if not records:
        print(f"No projects yet in {HOME}")
    for c in records:
        text = read(c)
        print(f"\n{c.parent}\n  {field(text, 'description')} ({field(text, 'status')}, updated {field(text, 'updated')})")
        out = tool("next.py", c.parent)
        print("  " + (out.stdout.strip() or "fail: steps.json can't be read").replace("\n", "\n  "))


def label(folder):
    """What a folder says it is for, in one line."""
    text = read(folder / "CONTEXT.md")
    if field(text, "description"):
        return field(text, "description")
    head = re.search(r"^# .+? [-\u2013\u2014:] (.+)$", text, re.M)
    first = next((ln.strip() for ln in body(text).splitlines() if ln.strip() and not ln.startswith("#")), "")
    return head[1].strip() if head else re.split(r"(?<=[.!?]) ", first)[0]


def rooms(folder):
    return [d for d in sorted(folder.iterdir()) if d.is_dir() and d.name[0] not in "_."]


def clip(text, size=CLIP):
    return text if len(text) <= size else text[:size].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."


def glossary(folder):
    """One line for each place, so the next thing opened is the right one."""
    out, found = [], notes(folder)
    for d in rooms(folder):
        if d.name != "library":
            out.append(f"- {d.name}/ : {clip(label(d) or 'no label yet', 130)}")
    if len(found) <= 20:
        out += [f"- {p.relative_to(folder).as_posix()} : {field(read(p), 'description')}" for p in found]
    else:
        out += [f"- {d.relative_to(folder).as_posix()}/_index.md : {label(d)}" for d in sorted({p.parent for p in found})]
    return out


def threads(folder):
    """The pages of the threads: one for each aspect of the project."""
    return [p for p in sorted((folder / "threads").glob("*.md")) if p.name not in ("CONTEXT.md", "_index.md")]


def how_far(steps, name):
    mine = [s for s in steps if s.get("thread") == name]
    return f", {sum(bool(s.get('done')) for s in mine)}/{len(mine)} steps done" if mine else ""


def check_threads(folder, steps):
    pages = {p.stem: read(p) for p in threads(folder)}
    errors = [f"{s['id']}: there is no page for its thread {s['thread']}; make it with the thread command"
              for s in steps if s.get("thread") and s["thread"] not in pages]
    for name, text in pages.items():
        if not field(text, "description") or field(text, "status") not in ("open", "finished"):
            errors.append(f"threads/{name}.md needs a description, and status: open or finished")
        if len(text) > LONG_NOTE:
            errors.append(f"threads/{name}.md is too long to open every time; move settled answers to library/")
    return errors


def thread(arg, title, covers):
    folder, slug = find(arg), slugify(title)
    if not slug or not covers.strip():
        sys.exit("fail: name the thread and say in one line what it covers")
    path = folder / "threads" / f"{slug}.md"
    if path.exists():
        sys.exit(f"fail: {path} already exists. Continue that thread, or choose another name.")
    write_new(folder / "threads/CONTEXT.md", "# Threads - one page for each aspect of the project\n\nWhat is decided about one aspect alone goes on its page. What holds for the whole project stays in `../CONTEXT.md`.\n")
    write(path, f"---\ntype: thread\ndescription: {json.dumps(covers.strip(), ensure_ascii=False)}\nstatus: open\nchat:\n---\n\n# {title.strip()}\n\n## Its files\n\n## Decided\n\n## Next\n")
    print(f"made: {path}\nIts steps in steps.json carry \"thread\": \"{slug}\". Work on it with: start {folder.name} {slug}")


def start_thread(arg, name):
    """What one thread needs, and nothing of the others but their names."""
    folder = find(arg)
    page = folder / "threads" / f"{slugify(name)}.md"
    if not page.is_file():
        sys.exit(f"fail: no such thread: {name}. There is: {', '.join(p.stem for p in threads(folder)) or 'none yet'}")
    steps, ctx = load_steps(folder), read(folder / "CONTEXT.md")
    mine = [s for s in steps if s.get("thread") == page.stem and not s.get("done")]
    parts = [
        ("Rules the person approved", [f"- {r['rule']}" + ("" if r.get("When", "always").lower() == "always" else f"  (when: {r['When']})")
                                       for place in (HOME, folder) for r in lessons(place) if r["state"] == "approved"]),
        ("Holds for the whole project", [ln for ln in facts(folder) if re.match(r"- \[(goal|constraint|preference|time)\]", ln)]),
        (f"This thread: {field(read(page), 'description')}", [body(read(page))]),
        ("Its steps (one page for a step: brief)", [f"- {s['id']}  {s['title']}  ({'ready' if is_ready(steps, s) else 'waits'})" for s in mine] or ["- none yet"]),
        ("Asked for here and not met yet", [f"- {r['id']} [{r['state']}] {r['want']}" for r in requests(folder)[0]
                                            if slugify(r["part"]) == page.stem and r["state"] in ("open", "not met")]),
        ("Other threads, not yours", [f"- {p.stem}: {field(read(p), 'description')}" for p in threads(folder) if p != page]),
    ]
    out = [f"{folder}", field(ctx, "description"), *[ln for title, lines in parts if lines for ln in ("", f"## {title}", *lines)],
           "", f"Anything else about the project: look {folder.name} words"]
    print("\n".join(out))


def start(arg):
    """The short brief: what always holds, what is next, and where the rest is. Whole lines only."""
    folder = find(arg)
    ctx, steps = read(folder / "CONTEXT.md"), load_steps(folder)
    rules = [r for place in (HOME, folder) for r in lessons(place)]
    checks = [f"- {s['id']}  {s['title']}  (proof: {s.get('evidence')})" for s in to_recheck(steps)[:2]]
    late = [f"- {p.relative_to(folder).as_posix()} (review by {field(read(p), 'review_by')})"
            for p in notes(folder) if re.fullmatch(DATE, field(read(p), "review_by")) and field(read(p), "review_by") < TODAY]
    ready = tool("next.py", folder).stdout.strip().splitlines()
    for s in [s for s in steps if is_ready(steps, s)]:
        if s.get("reads"):
            ready.append(f"  {s['id']} reads: {', '.join(s['reads'][:2])}" + (f" and {len(s['reads']) - 2} more" if len(s["reads"]) > 2 else ""))
    whole = [ln for ln in facts(folder) if re.match(r"- \[(goal|constraint|preference|bottleneck|time)\]", ln)]
    unmet = [f"- {r['id']} [{r['state']}] {r['part']}: {clip(r['want'], 120)}" for r in requests(folder)[0] if r["state"] in ("open", "not met")]
    short = ["- " + clip(re.sub(r" \((?:said|observed|assumed), as of .*$", "", ln[2:])) for ln in facts(folder) if ln not in whole]
    parts = [   # most important first: when space runs out, the end is dropped
        ("Rules the person approved", [f"- {r['rule']}" + ("" if r.get("When", "always").lower() == "always" else f"  (when: {r['When']})")
                                       for r in rules if r["state"] == "approved"]),
        ("Always holds", whole),
        ("Test again before new work", checks),
        ("Steps (one page for a step: brief)", ready),
        ("Asked for and not met yet (all of them: requests)", unmet[:REQUESTS_SHOWN] + ([f"- and {len(unmet) - REQUESTS_SHOWN} more"] if len(unmet) > REQUESTS_SHOWN else [])),
        ("Threads (one of them: start PROJECT THREAD)", [f"- {p.stem}: {field(read(p), 'description')} ({field(read(p), 'status')}{how_far(steps, p.stem)})" for p in threads(folder)]),
        ("Lessons waiting for a yes or no", [f"- {r['rule']}  (because: {r.get('Cause', '?')})" for r in rules if r["state"] == "proposed"]),
        ("Settled answers that may be out of date", late),
        ("Where everything is (open one, never all)", glossary(folder)),
        ("Already known, first words only (the whole line: look)", short[:MAX_CLIPPED]),
    ]
    out = [f"{folder}", f"{field(ctx, 'description')} ({field(ctx, 'status')}, updated {field(ctx, 'updated')})"]
    used, dropped = sum(map(len, out)), max(0, len(short) - MAX_CLIPPED)
    for title, lines in parts:
        shown = []
        for ln in lines:
            if used + len(ln) > START_LIMIT:
                dropped += 1
            else:
                shown.append(ln)
                used += len(ln) + 1
        if shown:
            out += ["", f"## {title}", *shown]
            used += len(title) + 5
    try:
        json.loads(read(folder / "steps.json"))
    except ValueError:
        out += ["", "steps.json can't be read. Fix it before new work."]
    if dropped:
        out += ["", f"{dropped} line(s) left out to stay short. Find them with look."]
    print("\n".join(out))


def request(arg, part, want, words=""):
    """Log one thing the person asked for. Asking again for something that was called done means it wasn't met."""
    folder = find(arg)
    one = lambda t: " ".join(t.split())
    part, want, words = one(part), one(want), one(words)
    items = requests_to_change(folder)
    if not part or not want:
        sys.exit("fail: name the part, such as a skill or a section, and what they want")
    same = lambda t: re.sub(r"\W+", " ", t.casefold()).strip()
    part = next((r["part"] for r in items if r["part"].casefold() == part.casefold()), part)
    old = next((r for r in items if r["part"] == part and same(r["want"]) == same(want)), None)
    if old:
        old["more"].append(f"Asked again ({TODAY})" + (f": \"{words}\"" if words else ""))
        old["state"] = "not met" if old["state"] == "done" else "open" if old["state"] == "dropped" else old["state"]
    else:
        old = {"id": f"r{max([int(r['id'][1:]) for r in items], default=0) + 1}", "state": "open", "want": want, "date": TODAY,
               "part": part, "more": [f"Words: \"{words}\""] if words else []}
        items.append(old)
    save_requests(folder, items)
    print(f"{old['id']} [{old['state']}] {old['part']}: {old['want']}")


A_RULE = re.compile(r"\b(?:always|never|every ?time|each time|whenever|from now on|automatic(?:ally)?|by itself)\b", re.I)


def sort_command(arg, cid, what, why=""):
    """Say what came out of one instruction in commands.md: the requests it became, or none and the reason."""
    folder = find(arg)
    path, known = folder / "commands.md", {r["id"] for r in requests(folder)[0]}
    line = re.search(rf"^- \[.\] {re.escape(cid)} .*$", read(path), re.M)
    if not line:
        sys.exit(f"fail: there is no command {cid} in {folder.name}/commands.md")
    ids = re.findall(r"r\d+", what)
    if what.strip().lower() == "none":
        if len(why.split()) < 2:
            sys.exit("fail: none needs the reason, in a few words")
        result = f"nothing to log: {' '.join(why.split())}"
    elif not ids or set(ids) - known:
        sys.exit(f"fail: name requests that exist, such as r1; log a new one with request first. Unknown: {', '.join(sorted(set(ids) - known)) or what}")
    else:
        result = ", ".join(ids)
    said = re.sub(r" -> (?:r\d+(?:, r\d+)*|nothing to log: .*)$", "", line[0])
    write(path, read(path).replace(line[0], said.replace("- [ ]", "- [x]", 1) + f" -> {result}"))
    print(f"{cid} -> {result}")


def check_commands(folder):
    return [f"{cid} in commands.md, from {day}, was never sorted; use sort" for cid, day in
            re.findall(rf"^- \[ \] (c\d+) ({DATE}) ", read(folder / "commands.md"), re.M) if day < TODAY]


def show_requests(arg, part=""):
    items = [r for r in requests(find(arg))[0] if part.casefold() in r["part"].casefold()]
    count = {s: sum(r["state"] == s for r in items) for s in ("open", "not met", "done", "dropped")}
    print(", ".join(f"{n} {s}" for s, n in count.items() if n) or "Nothing was asked for yet")
    for r in sorted(items, key=lambda r: list(count).index(r["state"])):
        print(f"- {r['id']} [{r['state']}] {r['part']}: {r['want']}")


def settle(arg, rid, state, what, words="", held=""):
    folder = find(arg)
    items = requests_to_change(folder)
    r = next((r for r in items if r["id"] == rid), None)
    if not r:
        sys.exit(f"fail: there is no request {rid}. Run requests to see them.")
    state, what, words = state.replace("-", " "), " ".join(what.split()), " ".join(words.split())
    if state not in ("done", "not met", "dropped", "open") or not what:
        sys.exit("fail: say done with the file that shows it, or not-met, dropped or open with the reason")
    if state == "done":
        problem = not_shown(what, words)
        if problem:
            sys.exit(f"fail: {rid} can't be called done: {problem}")
        if A_RULE.search(" ".join([r["want"], *r["more"][:1]])):       # a rule is only met when something keeps it
            problem = not_held(held) if held else "it is a rule for every time, so say what keeps it"
            if problem:
                sys.exit(f"fail: {rid} can't be called done: {problem}. Add \"script FILE\" or \"judgement: why no script can check it\" as the last word")
            r["more"] = [m for m in r["more"] if not m.startswith("Held by: ")] + [f"Held by: {' '.join(held.split())}"]
        r["more"] = [m for m in r["more"] if not m.startswith("Met by: ")] + [f"Met by: {what}" + (f" | {words}" if words else "") + f" ({TODAY})"]
    else:
        r["more"].append(f"{state.capitalize()}: {what} ({TODAY})")
    r["state"] = state
    save_requests(folder, items)
    print(f"{rid} [{state}] {r['want']}")


def not_held(held):
    kind, _, rest = held.strip().partition(" ")
    if kind == "script":
        path = Path(rest.strip()).expanduser()
        path = path if path.is_absolute() else HOME / path
        return "" if path.is_file() and path.suffix.lower() in CODE else f"{rest.strip()} is not a script that exists"
    return "" if kind == "judgement:" and len(rest.split()) >= 4 else "what keeps it is neither a script nor judgement with a reason"


def check_requests(folder, status):
    """What was called done must still be there to see."""
    items, bad = requests(folder)
    errors = [f"requests.md has a line that can't be read: {ln[:70]}" for ln in bad]
    ids = [r["id"] for r in items]
    errors += [f"requests.md uses {i} twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in items:
        if r["state"] == "done":
            met = next((re.fullmatch(rf"Met by: (.+?)(?: \| (.+))? \({DATE}\)", m) for m in r["more"] if m.startswith("Met by: ")), None)
            problem = not_shown(met[1], met[2] or "") if met else "nothing shows it"
            held = next((m.removeprefix("Held by: ") for m in r["more"] if m.startswith("Held by: ")), "")
            problem = problem or (not_held(held) if held else "")
            if problem:
                errors.append(f"{r['id']} was called done, but {problem}; fix it or settle it as not-met")
        elif status == "finished" and r["state"] != "dropped":
            errors.append(f"status is finished but {r['id']} is {r['state']}: {clip(r['want'], 60)}")
    return errors


def look(arg, words):
    """The glossary lookup: matching facts, rules, steps, answers and sections, best first."""
    folder = find(arg)
    small = {"the", "and", "for", "what", "how", "does", "are", "with", "who", "which", "where", "when", "our"}
    keys = [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in re.findall(r"\w{3,}", words.lower()) if w not in small]
    if not keys:
        sys.exit("fail: say what to look for, in one to four words")
    # (where, what to print, what to search, weight)
    found = [("CONTEXT.md", ln[2:], ln, 3) for ln in facts(folder)]
    found += [("CONTEXT.md#History", ln[2:], ln, 1) for ln in section(read(folder / "CONTEXT.md"), "History").splitlines() if ln.startswith("- ")]
    found += [("lessons.md", f"{r['rule']} ({r['state']})", r["rule"], 3) for place in (HOME, folder) for r in lessons(place) if r["state"] != "rejected"]
    found += [("requests.md", f"{r['id']} [{r['state']}] {r['part']}: {r['want']}", " ".join([r["want"], *r["more"]]), 3) for r in requests(folder)[0]]
    found += [("steps.json", f"{s['id']} {s['title']}" + (" (done)" if s.get("done") else ""), s["title"], 1) for s in load_steps(folder)]
    found += [("log.md", clip(" ".join(e.split()), 300), e, 1) for e in re.split(r"^## ", read(folder / "log.md"), flags=re.M)[1:]]
    found += [(p.relative_to(folder).as_posix(), field(read(p), "description"), read(p), 4) for p in notes(folder)]
    for p in sorted(folder.rglob("*.md")):
        rel = p.relative_to(folder).as_posix()
        if rel.split("/")[0] in ("_meta", "briefs", "library") or p.name in ("_index.md", "CONTEXT.md", "lessons.md", "log.md", "requests.md"):
            continue
        text = read(p)
        for _, _, title in headings(text):
            try:
                inside = named_part(text, title)
            except ValueError:
                continue
            line = next((ln.strip() for ln in inside.splitlines()[1:] if any(k in ln.lower() for k in keys)), "")
            found.append((f"{rel}#{title}", f"about {len(inside) // 4:,} tokens. {clip(line, 160)}", inside, 2))
    ranked = []
    for where, text, searched, weight in found:
        named = sum(k in f"{where} {text}".lower() for k in keys)
        hits = sum(k in f"{where} {text} {searched}".lower() for k in keys)
        if hits:
            ranked.append((-hits, -named, -weight, len(ranked), where, text))
    if not ranked:
        print("Not here under those words. Try one other word for it. If that finds nothing, find out, then file the answer.")
        return
    ranked.sort()
    if -ranked[0][0] < len(keys):
        print(f"No line has all of those words; the closest has {-ranked[0][0]} of {len(keys)}.")
    for _, _, _, _, where, text in ranked[:8]:
        print(f"{where} : {text}")
    best = folder / ranked[0][4]
    clear = len(ranked) == 1 or ranked[0][:2] < ranked[1][:2]      # on a tie, let the reader choose
    if clear and ranked[0][4].startswith("library/") and len(read(best)) <= WHOLE_FILE:
        print(f"\n## {ranked[0][4]}, whole\n\n{body(read(best))}")


# ---------- runs by itself ----------

def overview():
    print("Projects (the short brief of one: start NAME)")
    for c in sorted(HOME.glob("*/CONTEXT.md")) if HOME.exists() else []:
        text, steps = read(c), load_steps(c.parent)
        nxt = next((f"{s['id']} {s['title']}" for s in steps if is_ready(steps, s)), "nothing waiting")
        print(f"- {c.parent.name} ({field(text, 'status')}): {clip(field(text, 'description'), 110)} Next: {clip(nxt, 80)}")


def open_():
    """Printed into the skill each time it opens. It must never fail, or the skill would not open."""
    try:
        here = Path.cwd().resolve()
        inside = next((d for d in (here, *here.parents) if d.parent == HOME and (d / "CONTEXT.md").is_file()), None)
        start(str(inside)) if inside else overview()
    except (Exception, SystemExit) as e:
        log_error("memory.py: open")
        print(f"The memory could not open by itself ({e}). Run list, and tell the person.")


def spans(lines):
    """When this chat was running something, and what: (from, to, the call). Another chat's changes fall outside."""
    begun, out = {}, []
    clock = lambda t: datetime.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
    for ln in lines:
        when = re.search(r'"timestamp":"([^"]+)"', ln)
        if not when:
            continue
        if '"tool_use"' in ln:
            for i in re.findall(r'"id":"(toolu_\w+)"', ln):
                begun[i] = (clock(when[1]), ln)
        for i in re.findall(r'"tool_use_id":"(toolu_\w+)"', ln):
            if i in begun:
                t, call = begun.pop(i)
                out.append((t, float("inf") if '"run_in_background":true' in call else clock(when[1]), call))
    return out + [(t, float("inf"), call) for t, call in begun.values()]


def newest(folder, runs=None, notes_only=False):
    """When the work last changed, leaving out what the scripts write and anything behind a folder link.
    With runs: only what changed while this chat was running something that names the folder.
    With notes_only: only the files that remember things."""
    linked, times = getattr(os.path, "isjunction", lambda p: False), [0.0]
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ("_meta", "briefs", "__pycache__") and not linked(os.path.join(root, d))]
        here = os.path.relpath(root, folder)
        keep = lambda f: here == "threads" or here == "." and f in ("CONTEXT.md", "steps.json", "log.md", "lessons.md", "requests.md")
        times += [os.path.getmtime(os.path.join(root, f)) for f in files if f not in ("_index.md", "commands.md", "now.md") and (keep(f) or not notes_only)]
    if runs is not None:
        mine = [(a - 1, b + 1) for a, b, call in runs if folder.name in call]
        times = [0.0, *[t for t in times if any(a <= t <= b for a, b in mine)]]
    return max(times)


def close():
    """Before Claude may finish: check each project this chat worked on, and send Claude back once if it isn't saved."""
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    path = event.get("transcript_path") or ""
    if os.name == "nt" and path and not path.startswith("\\\\?\\"):
        path = "\\\\?\\" + os.path.abspath(path)          # chats sit in very long paths
    runs, chat = None, "saved"
    if path and os.path.isfile(path):
        chat = Path(path).stem
        with open(path, encoding="utf-8", errors="replace") as f:
            runs = spans(ln for ln in f if '"tool_use' in ln or '"tool_result"' in ln)
    problems = []
    for folder in [c.parent for c in sorted(HOME.glob("*/CONTEXT.md"))] if HOME.exists() else []:
        stamp = folder / "_meta/saved.json"
        try:
            stamps = dict(json.loads(read(stamp)))
        except (ValueError, TypeError):
            stamps = {}
        saved, changed = float(stamps.get(chat, stamps.get("saved", 0))), newest(folder, runs)
        if changed <= saved:
            continue                                       # nothing new from this chat, whatever other chats changed
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            failed = check(str(folder))
        lines = [ln.removeprefix("fail: ") for ln in said.getvalue().splitlines() if ln.startswith("fail")]
        if newest(folder, runs, notes_only=True) <= saved:
            lines.insert(0, "the work changed, but nothing about it was remembered")
        if lines or failed:
            problems += [f"{folder.name}: {ln}" for ln in lines or ["the check did not pass"]]
        else:
            stamps.pop(chat, None)
            write(stamp, json.dumps({**dict(list(stamps.items())[-19:]), chat: changed}) + "\n")
    if not problems:
        return
    if event.get("stop_hook_active"):                      # already sent back once: tell the person, don't loop
        print(json.dumps({"systemMessage": "The project memory is not fully saved. " + "; ".join(problems)[:600]}))
    else:
        print(json.dumps({"decision": "block", "reason": "The project memory is not saved yet. Fix this, then finish:\n- " + "\n- ".join(problems[:12])}))


def recheck(arg, sid, verdict, saw):
    folder = find(arg)
    steps = load_steps(folder)
    step = next((s for s in steps if s.get("id") == sid), None)
    if not step or not step.get("done"):
        sys.exit(f"fail: {sid} is not a finished step")
    if verdict not in ("pass", "fail") or not saw.strip():
        sys.exit('fail: say pass or fail, then what you saw')
    record = folder / "checks/rechecks.md"
    write(record, (read(record) or "# Finished steps, tested again\n\n") + f"- [{TODAY}] {sid} {verdict}: {saw.strip()}\n")
    step["rechecked_on"] = TODAY
    if verdict == "pass":
        save_steps(folder, steps)
        print(f"{sid} still holds")
        return
    reopened = [s for s in steps if s.get("done") and s["id"] in dependents(steps, sid) | {sid}]
    for s in reopened:
        s.update(done=False, done_on=None)
        s.pop("evidence", None)
    save_steps(folder, steps)
    print(f"reopened: {', '.join(s['id'] for s in reopened)}. Fix {sid} before anything new, then propose a lesson.")


def topic(arg, where, covers):
    folder = find(arg)
    path = folder / "library"
    parts = [slugify(p) for p in re.split(r"[\\/]", where) if slugify(p)]
    if not parts or not covers.strip():
        sys.exit("fail: name the topic and say in one line what it covers")
    for i, part in enumerate(parts):
        path = path / part
        line = covers.strip() if i == len(parts) - 1 else f"Everything about {part.replace('-', ' ')}"
        title = part.replace("-", " ").capitalize()
        write_new(path / "CONTEXT.md", f"---\ntype: topic\ndescription: {json.dumps(line, ensure_ascii=False)}\n---\n\n# {title}\n\nWhat is here: [_index.md](_index.md)\n")
    reindex(folder)
    print(f"ready: {path}")


# ---------- one step, one page ----------

def body(text):
    """The text without its header."""
    end = text.find("\n---", 3) if text.startswith("---") else -1
    return text[end + 4:].strip() if end != -1 else text.strip()


def headings(text):
    """(line number, level, title) of every heading that is not inside a code block."""
    out, fence = [], None
    for i, ln in enumerate(text.splitlines()):
        mark = re.match(r"\s*(```|~~~)", ln)
        if mark:
            fence = None if fence == mark[1] else fence or mark[1]
        elif not fence and (h := re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", ln)):
            out.append((i, len(h[1]), h[2]))
    return out


def named_part(text, name):
    """One section, from its heading to the next heading of the same level or higher."""
    heads = headings(text)
    hits = [h for h in heads if h[2].lower() == name.strip().lower()]
    if len(hits) != 1:
        names = ", ".join(h[2] for h in heads) or "none"
        raise ValueError(f"has {'no' if not hits else 'more than one'} section called '{name}'. Its sections: {names}")
    line, level, _ = hits[0]
    end = next((h[0] for h in heads if h[0] > line and h[1] <= level), None)
    return "\n".join(text.splitlines()[line:end]).strip()


def pull(folder, entry):
    """What a step's `reads` entry points to: its text, or None for something to open as it is."""
    where, _, name = str(entry).partition("#")
    path = Path(where).expanduser()
    path = path if path.is_absolute() else folder / path
    if not where or not path.exists():
        raise ValueError("does not exist")
    if path.is_dir() or path.suffix.lower() not in (".md", ".txt"):
        if name:
            raise ValueError("is not a text file, so it has no sections")
        return None
    text = body(read(path))
    if name:
        text = named_part(text, name)
    elif len(text) > WHOLE_FILE and len(headings(text)) > 2:
        raise ValueError(f"is long; name the section, as in {where}#{headings(text)[1][2]}")
    if not text:
        raise ValueError("is empty")
    if any(re.search(pattern, text) for pattern, _ in SECRETS) or re.search(r"^\s*<private>", text, re.M):
        raise ValueError("contains something private; it can't be copied")
    return text


def read_problems(folder, step):
    reads = step.get("reads", [])
    if not isinstance(reads, list):
        return [f"{step['id']}: reads must be a list"]
    out = []
    for entry in reads:
        try:
            pull(folder, entry)
        except ValueError as e:
            out.append(f"{step['id']} reads {entry}, which {e}")
    return out


def is_ready(steps, step):
    done = {s["id"] for s in steps if s.get("done")}
    return not step.get("done") and set(step.get("depends_on", [])) <= done and (step.get("defer_until") or "") <= TODAY


def brief(arg, sid):
    """Put one step on one page, so whoever does it reads only that."""
    folder = find(arg)
    steps = load_steps(folder)
    step = next((s for s in steps if s.get("id") == sid), None)
    if not step or not is_ready(steps, step):
        sys.exit(f"fail: {sid} is not ready. Run start to see which steps are.")
    errors = [f"{sid} does not say what it {what}: add \"{key}\" to steps.json"
              for key, what in (("reads", "reads"), ("writes", "writes"), ("check", "must pass")) if key not in step]
    errors = errors or read_problems(folder, step)
    if errors:
        sys.exit("\n".join("fail: " + e for e in errors))
    texts = {entry: pull(folder, entry) for entry in step["reads"]}
    rules = [f"- {r['rule']}" + ("" if r.get("When", "always").lower() == "always" else f"  (when: {r['When']})")
             for place in (HOME, folder) for r in lessons(place) if r["state"] == "approved"]
    rules += [ln for ln in facts(folder) if re.match(r"- \[(goal|time|constraint|preference|decision)\]", ln)]
    to_open = [f"- `{e}`" for e, t in texts.items() if t is None]
    parts = [f"# {sid} - {step['title']}",
             f"Project folder: `{folder}`. Paths start there. Everything you need is on this page"
             + (" and in the files under Open. " if to_open else ". ")
             + "Read nothing else. If something is missing or two things disagree, stop and say which.",
             f"## Make\n\n`{step['writes']}`", f"## Done when\n\n{step['check']}"]
    parts += ["## Rules\n\n" + "\n".join(rules)] if rules else []
    parts += ["## Open\n\n" + "\n".join(to_open)] if to_open else []
    parts += ["## What you need"] if any(texts.values()) else []
    parts += [f'<from file="{e}">\n{t}\n</from>' for e, t in texts.items() if t]
    parts += ["## Report back\n\nSave the result where Make says and run the check for real. Then answer in five lines at most: "
              "done or stuck, what the check showed, and anything the person has to decide. Don't paste the result."]
    page = "\n\n".join(parts) + "\n"
    if len(page) > BRIEF_LIMIT:
        big = sorted(((len(t), e) for e, t in texts.items() if t), reverse=True)[:3]
        sys.exit(f"fail: the brief has {len(page):,} characters and may have {BRIEF_LIMIT:,}. Name smaller sections or split the step. "
                 "Longest: " + ", ".join(f"{e} ({n:,})" for n, e in big))
    path = folder / "briefs" / f"{slugify(sid)}.md"
    write(path, page)
    print(f"ready: {path} (about {len(page) // 4:,} tokens)")


# ---------- the save check ----------

def check_profile(folder, ctx):
    errors, seen, lines = [], {}, facts(folder)
    for ln in lines:
        m = FACT.match(ln)
        if not m:
            errors.append(f"profile line has no type, source or date: {ln[:70]}")
            continue
        if ln[3:].split("]")[0] not in TYPES:
            errors.append(f"profile line has an unknown type: {ln[:70]}")
        try:
            datetime.date.fromisoformat(m[3])
        except ValueError:
            errors.append(f"profile line has a date that does not exist: {ln[:70]}")
        if m[2] == "said" and m[3] >= QUOTE_FROM and not re.search(r'"[^"]{3,}"', m[1]):
            errors.append(f"marked as the person's words without the words: {ln[:60]}. Quote them in the line, or write assumed")
        key = re.sub(r"\W+", " ", m[1].lower()).strip()
        if key in seen:
            errors.append(f"the same fact is written twice: {m[1][:60]}")
        seen[key] = 1
    if len(lines) > MAX_FACTS:
        errors.append(f"profile has {len(lines)} facts; keep it to {MAX_FACTS}")
    for ln in section(ctx, "History").splitlines():
        if ln.startswith("- ") and not re.search(rf"superseded {DATE}", ln):
            errors.append(f"history line does not say when it was superseded: {ln[:60]}")
    return errors


def check_lessons(folder, place):
    errors = []
    text = read(folder / "lessons.md")
    if len(re.findall(r"^## ", text, re.M)) != len(LESSON.findall(text)):
        errors.append(f"{place}: a heading is not '## [YYYY-MM-DD] proposed | rule'")
    for r in lessons(folder):
        name = f"{place}: \"{r['rule'][:45]}\""
        if r["state"] not in ("proposed", "approved", "rejected"):
            errors.append(f"{name} is '{r['state']}'; use proposed, approved or rejected")
        missing = [k for k in ("Happened", "Cause", "Check", "When") if not r.get(k)]
        if missing:
            errors.append(f"{name} has no {', '.join(missing)}")
        if r["state"] in ("approved", "rejected") and not re.search(rf"\(said, as of {DATE}\)", r.get("Answer", "")):
            errors.append(f"{name} is {r['state']} without the person's own answer")
    return errors


def check_library(folder):
    errors, lib = [], folder / "library"
    for d in [p for p in lib.rglob("*") if p.is_dir()]:
        rel = d.relative_to(folder).as_posix()
        if not field(read(d / "CONTEXT.md"), "description"):
            errors.append(f"{rel} does not say what it covers; make topics with the topic command")
        here = [p for p in notes(folder) if p.parent == d]
        if len(here) > MAX_NOTES:
            errors.append(f"{rel} holds {len(here)} notes; split it into subtopics of {MAX_NOTES} or fewer")
    for p in notes(folder):
        rel, text = p.relative_to(folder).as_posix(), read(p)
        if p.parent == lib:
            errors.append(f"{rel} is loose; put it in a topic")
        if not field(text, "description") or not re.fullmatch(DATE, field(text, "as_of")):
            errors.append(f"{rel} needs a description and an as_of date")
        if field(text, "as_of") >= "2026-12-28" and re.match(r"What is .+ good for, and what would we take", field(text, "description")):
            for part, ask in (("How big here", "count the problem in the person's own work"), ("Tested by others", "look once for a test by someone other than the maker")):
                if not re.search(rf"\*\*{part}:\*\*\s*\S+\s+\S+", text) or part == "How big here" and not re.search(rf"\*\*{part}:\*\*[^\n]*\d", text):
                    errors.append(f"{rel} has no '{part}' line; {ask} and write down what came out")
        if len(text) > LONG_NOTE:
            errors.append(f"{rel} is too long for one answer; split it by question")
        if field(text, "status") not in ("settled", "open"):
            errors.append(f"{rel} needs status: settled or open")
        proof = section(text, "Sources")
        if field(text, "status") == "settled" and not re.search(r"sources/raw/|https?://|\bsaid\b|\bobserved\b", proof):
            errors.append(f"{rel} is settled but its Sources section proves nothing")
    return errors


def check_glossary(folder):
    """Everything can be found from the brief, and nothing is remembered twice."""
    errors = [f"{d.name}/ has no CONTEXT.md that says in one line what it is for" for d in rooms(folder) if not label(d)]
    core = [re.sub(r" \((?:said|observed|assumed), as of .*$", "", ln) for ln in facts(folder)]
    for i, one in enumerate(core):
        for two in core[i + 1:]:
            if re.findall(r"\d+", one) == re.findall(r"\d+", two) and difflib.SequenceMatcher(None, one, two).ratio() > .9:
                errors.append(f"two profile lines say the same thing; keep one: {clip(one)}")
    return errors


def check_sources(folder):
    """Originals never change: remember a fingerprint of each one and compare."""
    raw, ledger = folder / "sources/raw", folder / "_meta/originals.json"
    try:
        known = json.loads(read(ledger) or "{}")
    except ValueError:
        return ["_meta/originals.json can't be read; restore it"]
    errors, found, names = [], {}, {}
    for p in sorted(raw.rglob("*")):
        if p.is_file():
            rel = p.relative_to(raw).as_posix()
            found[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
            if p.stem in names:
                errors.append(f"two originals are called {p.stem}; rename the newer one")
            names[p.stem] = rel
            if p.suffix == ".md" and rel not in known and not re.search(rf"^Source: .+{DATE}", read(p), re.M):
                errors.append(f"sources/raw/{rel} needs a first line: Source: where it came from (saved YYYY-MM-DD)")
    for rel, old in known.items():
        if rel not in found:
            errors.append(f"original sources/raw/{rel} is gone")
        elif found[rel] != old["sha256"]:
            errors.append(f"original sources/raw/{rel} was changed; put it back and write in library/ instead")
    if not errors and set(found) - set(known):
        known.update({rel: {"sha256": h, "added": TODAY} for rel, h in found.items() if rel not in known})
        write(ledger, json.dumps(known, indent=2, ensure_ascii=False) + "\n")
        write(folder / "_meta/sources.txt", "".join(f"{stem} = {rel}\n" for stem, rel in sorted(names.items())))
    return errors


def luhn(digits):
    total = sum(sum(divmod(int(d) * 2, 10)) if i % 2 else int(d) for i, d in enumerate(reversed(digits)))
    return total % 10 == 0


def check_private(folder):
    errors = []
    for p in folder.rglob("*"):
        if (p.suffix.lower() not in TEXT_FILES and not p.name.startswith(".env")) or not p.is_file():
            continue
        rel, text = p.relative_to(folder).as_posix(), read(p)
        errors += [f"{rel} contains {what}; take it out" for pattern, what in SECRETS if re.search(pattern, text)]
        cards = [re.sub(r"\D", "", m) for m in re.findall(r"(?<![\w.-])(?:\d[ -]?){12,18}\d(?![\w-])", text)]
        if any(luhn(c) and c[0] in "3456" and len(set(c)) > 1 for c in cards):
            errors.append(f"{rel} contains what looks like a card number; take it out")
        if re.search(r"^\s*<private>", text, re.M):
            errors.append(f"{rel} contains text marked <private>; take it out")
    return errors


def check_proof(steps, name):
    """A finished step needs a check that could fail, and evidence that belongs to it alone."""
    out, used = [], [s.get("evidence") for s in steps if s.get("done")]
    for s in steps:
        if not s.get("done") or (s.get("done_on") or "") < PROOF_FROM:
            continue
        if not s.get("check"):
            out.append(f"{s['id']} is finished but has no check that could fail")
        if s.get("evidence") and s["evidence"] == f"{name}/{s.get('writes')}":
            out.append(f"{s['id']} uses its own result as the proof; show how it was checked")
        if s.get("evidence") and used.count(s["evidence"]) > 1:
            out.append(f"{s['id']} shares its proof with another step; give each its own")
    return out


def check(arg, extra=None):
    folder = find(arg)
    missing = [n for n in ("steps.json", "log.md") if not (folder / n).is_file()]
    if missing:
        print("fail: missing " + ", ".join(missing))
        return 1
    complete(folder)
    reindex(folder)
    ctx, steps = read(folder / "CONTEXT.md"), load_steps(folder)
    status = field(ctx, "status")
    errors = check_profile(folder, ctx)
    out = tool("check_steps.py", folder)
    if out.returncode:
        errors += [ln.removeprefix("fail: ") for ln in out.stdout.splitlines() if ln.startswith("fail")] or ["steps.json can't be read"]
    for s in steps:
        if s.get("done"):   # a used brief is an old copy of the facts
            (folder / "briefs" / f"{slugify(s['id'])}.md").unlink(missing_ok=True)
        elif is_ready(steps, s):
            errors += read_problems(folder, s)
    errors += check_proof(steps, folder.name)
    waiting = to_recheck(steps)
    if waiting and status != "finished" and not any(s.get("rechecked_on") == TODAY for s in steps):
        errors.append(f"no finished step was tested again today; start with {waiting[0]['id']}")
    if any(s.get("done") for s in steps) and not any(ln.startswith("- [goal]") for ln in facts(folder)):
        errors.append("work is done but the profile has no [goal] line")
    errors += check_lessons(folder, "lessons.md") + check_lessons(HOME, "shared lessons.md")
    errors += check_threads(folder, steps) + check_requests(folder, status) + check_commands(folder)
    errors += check_library(folder) + check_sources(folder) + check_private(folder) + check_glossary(folder)
    for script, word, *skip in (("icm/links.py", "dead link", "--skip", "briefs"), ("icm/quotes.py", "quote")):
        out = tool(script, folder, *skip)
        if out.returncode:   # links.py lists problems first; quotes.py lists them after "N problem(s):"
            lines = re.split(r"problem\(s\):", out.stdout)[-1].splitlines() or [out.stderr.strip()[-200:]]
            errors += [f"{word}: {ln.strip()}" for ln in lines if ln.strip() and "links and inputs checked" not in ln][:8]
    if extra:
        errors += extra(folder, steps, status)
    if field(ctx, "updated") != TODAY:
        errors.append("CONTEXT.md was not updated today")
    entries = re.findall(rf"^## \[({DATE})\]", read(folder / "log.md"), re.M)
    if not entries or entries[-1] != TODAY:
        errors.append("log.md has no entry for today")
    for e in errors:
        print("fail:", e)
    print("pass" if not errors else f"{len(errors)} problem(s) in {folder}")
    return 1 if errors else 0


def one_at_a_time(run):
    """Several chats save to the same project. Each command waits for the one before it, so no line is lost."""
    lock = HOME / "_meta" / "saving.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(300):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except OSError:      # taken; a lock older than a minute was left by a command that was cut off
            try:
                if time.time() - lock.stat().st_mtime > 60:
                    lock.unlink()
            except OSError:
                pass
            time.sleep(0.1)
    else:
        print("fail: another chat has been saving for 30 seconds; run this again")
        return 1
    try:
        return run()
    finally:
        lock.unlink(missing_ok=True)


def now_page(folder):
    """The whole picture on one short page for the person. A script writes it at every save, so keeping it current costs no tokens."""
    steps, ctx = load_steps(folder), read(folder / "CONTEXT.md")
    ready = [s for s in steps if is_ready(steps, s)]
    bare = lambda ln: re.sub(r" \((?:said|observed|assumed), as of .*$", "", ln)
    decided = re.findall(r"^- \[(?:decision|preference)\] (.+)$", ctx, re.M)
    decided.sort(key=lambda ln: (re.findall(DATE, ln) or [""])[-1])
    said = re.findall(rf'^- \[.\] c\d+ ({DATE}) chat \w+: "(.*)"(.*)$', read(folder / "commands.md"), re.M)
    wishes = [r for r in requests(folder)[0] if r["state"] in ("open", "not met")]
    count = {}
    for r in wishes:
        count[r["part"]] = count.get(r["part"], 0) + 1
    title = re.search(r"^# (.+)$", ctx, re.M)
    parts = [
        ("Waits for you", [f"- {s['title']} ({s['id']})" for s in ready if s.get("owner", "Claude") != "Claude"] or ["- nothing"]),
        ("Next for Claude", [f"- {clip(s['title'], 160)} ({s['id']})" for s in ready if s.get("owner", "Claude") == "Claude"][:4] or ["- nothing"]),
        ("Decided last", [f"- {clip(bare(ln), 200)}" for ln in decided[::-1][:6]]),
        ("You said last", [f"- {day}: {clip(words, 200)}{' (' + after.removeprefix(' -> ') + ')' if after else ' (not sorted yet)'}" for day, words, after in said[::-1][:4]]),
        ("Finished last", [f"- {day}: {what}" for day, what in re.findall(rf"^## \[({DATE})\] \w+ \| (.+)$", read(folder / "log.md"), re.M)[::-1][:6]]),
        ("Wishes not met yet", [", ".join(f"{part} {n}" for part, n in sorted(count.items(), key=lambda x: -x[1]))] if count else []),
    ]
    head = (f"# Now: {title[1] if title else folder.name}\n\n{sum(bool(s.get('done')) for s in steps)} of {len(steps)} steps done, {len(wishes)} wishes not met yet. "
            f"Written by a script at every save, last on {datetime.datetime.now():%Y-%m-%d at %H:%M}.\n")
    write(folder / "now.md", head + "".join(f"\n## {name}\n\n" + "\n".join(lines) + "\n" for name, lines in parts if lines))


def save_with_page(argv, template, extra):
    code = run_command(argv, template, extra)
    if len(argv) > 1 and argv[0] != "new":
        try:
            now_page(find(argv[1]))
        except (Exception, SystemExit):
            log_error("memory.py: now.md")      # the page is a view; a save never fails because of it
    return code


def main(argv, template=None, extra=None):
    if argv and argv[0] in ("new", "thread", "topic", "request", "settle", "recheck", "sort", "check"):
        return one_at_a_time(lambda: save_with_page(argv, template, extra))
    return run_command(argv, template, extra)


def run_command(argv, template=None, extra=None):
    cmd, args = (argv[0] if argv else ""), argv[1:]
    if cmd == "list" and not args:
        return list_projects()
    if cmd == "new" and len(args) == 1:
        return new(args[0], template)
    if cmd == "start" and len(args) == 1:
        return start(args[0])
    if cmd == "start" and len(args) == 2:
        return start_thread(*args)
    if cmd == "thread" and len(args) == 3:
        return thread(*args)
    if cmd == "look" and len(args) >= 2:
        return look(args[0], " ".join(args[1:]))
    if cmd == "open" and not args:
        return open_()
    if cmd == "close" and not args:
        return close()
    if cmd == "brief" and len(args) == 2:
        return brief(*args)
    if cmd == "recheck" and len(args) == 4:
        return recheck(*args)
    if cmd == "topic" and len(args) == 3:
        return topic(*args)
    if cmd == "request" and len(args) in (3, 4):
        return request(*args)
    if cmd == "requests" and len(args) in (1, 2):
        return show_requests(*args)
    if cmd == "sort" and len(args) in (3, 4):
        return sort_command(*args)
    if cmd == "settle" and len(args) in (4, 5, 6):
        return settle(*args)
    if cmd == "check" and len(args) == 1:
        return check(args[0], extra)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
