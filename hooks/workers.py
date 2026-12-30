#!/usr/bin/env python3
"""The checklist of each worker: the rules a person made for one skill, which it has to answer one by one each time it works.

    python -I workers.py show [WORKER] [--for claude|gpt]                           every worker with a list, or one list; --for: as that model needs it
    python -I workers.py add WORKER claude|gpt|any "the rule" --said "their words" [--only PROJECT]
    python -I workers.py drop WORKER RULE

Next to those rules stands what a worker learned from its own work: `route.py learned SESSION WORKER "the lesson" "what showed it"`.
Those lines come with it too, but they are for its judgement: nobody has to answer them, and the oldest goes when there are too many.

A worker is a skill, or `everyone` for what holds in every chat (five rules at most, because it is read every time).
The lists are plain pages the person can open: _workers/ in their Projects folder, or essentials/workers/ in the files of a
claude.ai project. A rule that ships with the pack stands in the skill's own references/checklist.md, in the same form.

When a worker opens, Claude gets the rules for Claude and for any model. Before it may finish, each needs `route.py did` or
`route.py not`, and the page shows what came of it last time. Rules for GPT are never given to Claude: `show WORKER --for gpt`
prints the list to paste there, where no script checks it.
"""
import functools
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from config import alone, note_file

MODELS = {"any": "For any model", "claude": "Only for Claude", "gpt": "Only for GPT"}
MOST, MOST_EVERYONE, LONG = 12, 5, 200
LESSONS = 8                 # that a worker keeps
APART = ("cobra",)          # works in a chat of its own, so it gets its list with route.py's brief
LINE = re.compile(r"^- \[([ x])\] ([rpl]\d+) (.+?)(?: \| only: (.+?))? \| (?:said|saw): \"(.*?)\", (\S+)(?: \| cobra: (\S+))?(?: \| last: (.+))?$")


def folder():
    shared = config.shared()
    return shared / "workers" if shared else config.PROJECTS / "_workers"


def file(worker):
    return folder() / f"{worker}.md"


def read(path):
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    out, model = [], ""
    for ln in text.splitlines():
        model = next((m for m, head in MODELS.items() if ln.strip() == f"## {head}"), model)
        found = LINE.match(ln)
        if found and model:
            done, number, rule, only, said, day, cobra, last = found.groups()
            out.append({"id": number, "model": model, "done": done == "x", "rule": rule, "only": only or "", "said": said, "day": day, "cobra": cobra or "", "last": last or ""})
    return out


def rules(worker):
    return [*read(config.SKILLS_DIR / worker / "references" / "checklist.md"), *read(file(worker))]


def learnt(r):
    return r["id"].startswith("l")


def line(r):
    return (f"- [{'x' if r['done'] else ' '}] {r['id']} {r['rule']}" + (f" | only: {r['only']}" if r["only"] else "") +
            f" | {'saw' if learnt(r) else 'said'}: \"{r['said']}\", {r['day']}" + (f" | cobra: {r['cobra']}" if r.get("cobra") else "") + (f" | last: {r['last']}" if r["last"] else ""))


def save(worker, found):
    parts = [f"# Checklist: {worker}\n\nWhat {worker} has to do. A tick means it was done the last time it came up, and `last` says what shows it. `cobra` is the day it was certified: it will be remembered, it sits in the right place, and it is worded for its model.\n"]
    for model, head in MODELS.items():
        mine = [line(r) for r in found if r["model"] == model]
        parts.append(f"## {head}\n\n" + ("\n".join(mine) if mine else "Nothing yet.") + "\n")
    folder().mkdir(parents=True, exist_ok=True)
    file(worker).write_text("\n".join(parts), encoding="utf-8", newline="\n")


def tidy(text, limit):
    return " ".join(text.split()).replace('"', "'").replace(" | ", " / ")[:limit]


def on_its_page(work):
    """Two chats can change the same checklist, so one at a time reads it and writes it back. The worker is the first argument, or stands in the path."""
    @functools.wraps(work)
    def inside(worker, *a, **k):
        with alone(f"workers-{Path(worker).stem}"):
            return work(worker, *a, **k)
    return inside


@on_its_page
def add(worker, model, rule, said, only=""):
    found, most = read(file(worker)), MOST_EVERYONE if worker == "everyone" else MOST
    if model not in MODELS or not rule.strip() or not said.strip():
        return 'usage: add WORKER claude|gpt|any "the rule" --said "their words". Take `any` only when they meant every model'
    if len(" ".join(rule.split())) > LONG:
        return f"too long: say it in {LONG} characters"
    if any(r["rule"] == tidy(rule, LONG) and r["model"] == model for r in found):
        return ""
    if sum(not learnt(r) for r in found) >= most:
        return f"{worker} is full ({most} rules). Join two or drop the weakest first:\n" + "\n".join(map(line, found))
    number = max([int(r["id"][1:]) for r in found if not learnt(r)], default=0) + 1
    save(worker, [*found, {"id": f"r{number}", "model": model, "done": False, "rule": tidy(rule, LONG), "only": tidy(only, 60),
                           "said": tidy(said, 200), "day": time.strftime("%Y-%m-%d"), "last": ""}])
    return ""


@on_its_page
def learn(worker, lesson, saw):
    """(kept, what to tell). A worker, or whoever watched it, keeps what its own work showed. It needs no word from the person, so it never outranks one."""
    lesson, saw = tidy(config.hide(lesson), 10_000), tidy(config.hide(saw), 200)
    if not lesson or not saw:
        return False, "a lesson needs what showed it"
    if len(lesson) > LONG:
        return False, f"too long: say it in {LONG} characters"
    if worker not in config.SKILLS:
        return False, f"no such worker: {worker}. A lesson belongs to one skill, never to every chat: {', '.join(config.SKILLS)}"
    page = config.SKILLS_DIR / worker / "SKILL.md"
    if re.search(r"^\s+updates:\s*never\s*$", page.read_text(encoding="utf-8"), re.M):
        return False, f"the person chose that {worker} changes only when they ask. Tell them what you saw instead"
    found = read(file(worker))
    known = next((r for r in found if r["rule"] == lesson), None)
    if known:
        return False, (f"{worker} knows this since {known['day']}, and it happened again, so a line beside the page isn't enough. "
                       f"Repair the page itself with coordinator2: {page.as_posix()}. Then drop {known['id']}")
    mine = [r for r in found if learnt(r)]
    gone = mine[0] if len(mine) >= LESSONS else None
    number = max([int(r["id"][1:]) for r in mine], default=0) + 1
    save(worker, [*(r for r in found if r is not gone), {"id": f"l{number}", "model": "claude", "done": False, "rule": lesson, "only": "", "said": saw, "day": time.strftime("%Y-%m-%d"), "last": ""}])
    return True, (f"Kept for {worker}: it comes with every next time {worker} works. Say so in one line of your answer."
                  + (f"\n{worker} keeps {LESSONS} lessons, so the oldest went: \"{gone['rule']}\". If that one still matters more, put it into the page with coordinator2." if gone else ""))


def opened(sid, worker):
    """This worker starts now: its rules are open again. Returns them for Claude with what it learned, or nothing when it has none."""
    found = [r for r in rules(worker) if r["model"] != "gpt"]
    lessons, found = [r for r in found if learnt(r)], [r for r in found if not learnt(r)]
    out = []
    if found:
        with alone(sid):
            note_file(sid, due={**(note_file(sid).get("due") or {}), worker: {r["id"]: r["rule"] for r in found}})
        import route
        out.append(f"Checklist of {worker}. The person made these rules; do each one:\n"
                   + "\n".join(f"- {r['id']}: {r['rule']}" + (f" (only in {r['only']})" if r["only"] else "") for r in found)
                   + f"\nAnswer each before you finish: {route.command(sid, 'did')} {worker} RULE \"what shows it\", or `not` in place of `did`, with the reason it has no place here.")
    if lessons:
        out.append(f"What {worker} learned from earlier work, to use where it fits. The person's own words go before it:\n" + "\n".join(f"- {r['rule']}" for r in lessons))
    return "\n\n".join(out)


@on_its_page
def certified(path, words):
    """Cobra's short look passed: the page says so next to the rule."""
    worker, flat = Path(path).stem, " ".join(words.split())
    if Path(path) != file(worker).resolve():
        return
    save(worker, [{**r, "cobra": time.strftime("%Y-%m-%d")} if flat in r["rule"] else r for r in read(file(worker))])


def left(sid):
    return [(worker, number, rule) for worker, due in (note_file(sid).get("due") or {}).items() for number, rule in due.items()]


def answer(sid, worker, number, done, why):
    with alone(sid), alone(f"workers-{worker}"):
        return _answer(sid, worker, number, done, why)


def _answer(sid, worker, number, done, why):
    due = note_file(sid).get("due") or {}
    if number not in (due.get(worker) or {}):
        return f"{worker} has no open rule {number}. Open: {', '.join(f'{w} {n}' for w, n, _ in left(sid)) or 'none'}"
    note_file(sid, due={**due, worker: {n: r for n, r in due[worker].items() if n != number}})
    found = read(file(worker))
    if done and any(r["id"] == number for r in found):
        save(worker, [{**r, "done": True, "last": f"done {time.strftime('%Y-%m-%d')}, {tidy(why, 160)}"} if r["id"] == number else r for r in found])
    elif any(r["id"] == number for r in found):
        save(worker, [{**r, "done": False, "last": f"left out {time.strftime('%Y-%m-%d')}, {tidy(why, 160)}"} if r["id"] == number else r for r in found])
    return ""


def names():
    own = [p.stem for p in folder().glob("*.md")] if folder().is_dir() else []
    return sorted({*own, *(p.parent.parent.name for p in config.SKILLS_DIR.glob("*/references/checklist.md"))})


def main(argv):
    given = {}
    for name in ("--said", "--only", "--for"):
        if name in argv:
            i = argv.index(name)
            given[name], argv = " ".join(argv[i + 1:i + 2]), argv[:i] + argv[i + 2:]
    if argv == ["show"]:
        return print("\n".join(f"{w}: {len(rules(w))} rules, {file(w) if file(w).is_file() else 'in the pack'}" for w in names()) or "No worker has a checklist yet.")
    if len(argv) < 2 or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", argv[1]):
        sys.exit(__doc__)
    verb, worker = argv[:2]
    if verb == "show" and len(argv) == 2:
        model = given.get("--for", "")
        found = [r for r in rules(worker) if not model or r["model"] in ("any", model)]
        return print("\n".join(f"- {r['rule']}" if model else f"{MODELS[r['model']]}: {line(r)[2:]}" for r in found) or f"{worker} has no rules" + (f" for {model}" if model else ""))
    if verb == "add" and len(argv) == 4:
        problem = add(worker, argv[2], argv[3], given.get("--said", ""), given.get("--only", ""))
        return sys.exit(problem) if problem else print(f"On the checklist of {worker}: {file(worker)}")
    if verb == "drop" and len(argv) == 3:
        with alone(f"workers-{worker}"):
            found = read(file(worker))
            if not any(r["id"] == argv[2] for r in found):
                sys.exit(f"{worker} has no rule {argv[2]} of its own")
            save(worker, [r for r in found if r["id"] != argv[2]])
        return print(f"Dropped {argv[2]}")
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
