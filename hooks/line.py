#!/usr/bin/env python3
"""The line: every open request of a claude.ai project in one numbered order, in a plain file that all its chats share.

    python -I line.py show                                      the whole line
    python -I line.py add "what they want" ["and this"] ...     at the end, before any work on it starts; prints the numbers
    python -I line.py word N "what they want now"               they changed the request itself
    python -I line.py aside "why"                               this message's work is no request of its own, so it needs no number
    python -I line.py now N --thread "this thread's title"      this thread starts on it
    python -I line.py set N next|needs|unproven|done|parked|past ["what is missing, where it can be used, or what replaced it"]
    python -I line.py move N TO --said "their words"            only the person changes the order

One thread builds one thing: `now` is refused while that thread's last one is still open, and when it would jump over an older
request that is free, unless --said holds the person's words for it. `done` means the person can use it, so it needs a note on where; `past`
needs the request that replaced it. Rows stay, so a number keeps its meaning. A page that shows the
line to the person is a copy of this file.

The file is essentials/line.md in the project's files; `add` begins it. A change waits until the chat has a request on Now, or says
why its work is none (rules.py asks `ask` below). After three times the work goes on and the person hears it.
"""
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

STOPS = 3                   # how often a change outside the line is stopped for one message
STATES = {"now": "Now", "next": "Next", "needs": "Needs you", "unproven": "Not proven", "done": "Done", "parked": "Parked", "past": "Moved past"}
SHOWN = {"done": "where the person can use it. Built but not seen working for real is `unproven`", "past": "which newer request replaced it"}
LINE = re.compile(r"^\d+\. \[(" + "|".join(STATES.values()) + r")\] (.+?)(?: \| thread: (.+?))?(?: \| note: (.+))?$")
TOP = "# The line\n\nEverything open, in the order it gets done. Changed with hooks/line.py of Essentials, so the numbers and states stay right.\n\n"


def file():
    shared = config.shared()
    return shared / "line.md" if shared else None


def read():
    try:
        found = [LINE.match(ln) for ln in file().read_text(encoding="utf-8").splitlines()]
    except (OSError, AttributeError):
        return []
    return [{"state": m[1], "what": m[2], "thread": m[3] or "", "note": m[4] or ""} for m in found if m]


def text(items):
    return "".join(f"{i}. [{r['state']}] {r['what']}" + (f" | thread: {r['thread']}" if r["thread"] else "") + (f" | note: {r['note']}" if r["note"] else "") + "\n"
                   for i, r in enumerate(items, 1))


def tidy(words):
    return " ".join(config.hide(words).split()).replace(" | ", " / ")[:300]


def command():
    return f"{config.python()} -I \"{Path(__file__).resolve().as_posix()}\""


def note(sid):
    """What the question for each message adds in a claude.ai project. The long command comes once, and again after a summary of the chat."""
    if not file():
        return ""
    now = config.note_file(sid)
    part = (now.get("summaries") or 0) + 1
    if now.get("line_told") == part:
        return "\nNew requests go in the line first (line.py add); they hear the numbers."
    config.note_file(sid, line_told=part)
    return f"\nNew requests go in the line before any work, and they hear the numbers: {command()} add \"what they want\" \"and this\"; then `now N --thread \"this thread's title\"` on the one you start."


def ask(sid):
    """Why a change waits, and what the person hears when it was stopped too often: this chat works on nothing in the line. (reason, message)"""
    if not file():
        return "", ""
    now = config.note_file(sid)
    message = now.get("message") or 0
    asked, times = now.get("line_asked") or (0, 0)
    times = times if asked == message else 0
    if message == now.get("aside") or times > STOPS or any(r["state"] == "Now" and r["what"] == now.get("line") for r in read()):
        return "", ""
    config.note_file(sid, line_asked=(message, times + 1))
    if times == STOPS:
        return "", "Claude works on something that isn't marked as its current request in the line, and was stopped three times for it. The work goes on."
    return (f"Which request in the line is this? {command()} show; `add` it if it isn't there, then `now N --thread \"this thread's title\"`. One at a time: finish or set the last one first. "
            "If this is no request of its own, `aside \"why\"`. Then run this call again."), ""


def chat(**new):
    """This chat's own note, when the app says which chat a command runs in."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    return config.note_file(sid, **new) if re.fullmatch(r"[\w-]+", sid) else {}


def start(items, n, thread, said):
    """This thread begins number n. Returns why it can't."""
    mine, same = items[n - 1], lambda r: r["thread"].casefold() == thread.casefold()
    if not thread:
        return "say which thread starts on it: --thread \"its title\""
    if mine["state"] == "Now" and mine["thread"] and not same(mine):
        return f"{mine['thread']} is on it already"
    busy = next((i for i, r in enumerate(items, 1) if r["state"] == "Now" and same(r) and i != n), 0)
    if busy:
        return f"this thread is still on {busy}, \"{items[busy - 1]['what']}\". Finish it first, or set it to what it waits for"
    older = next((i for i, r in enumerate(items[:n - 1], 1) if r["state"] == "Next" and (not r["thread"] or same(r))), 0)
    if older and not said:
        return f"{older}, \"{items[older - 1]['what']}\", was asked for earlier and is free. Take that one, or give the person's words for going first: --said"
    mine.update(state="Now", thread=thread, note=f"went first: \"{said}\"" if older else "")
    return ""


def change(verb, plain, thread="", said=""):
    """(why not, what to print)"""
    with config.alone("line"):
        items = read()
        n = int(plain[0]) if verb != "add" and plain[0].isdigit() else 0
        if verb == "add":
            new = []
            for what in map(tidy, plain):
                known = next((i for i, r in enumerate(items, 1) if r["what"].casefold() == what.casefold()), 0)
                if known and len(plain) == 1:
                    return f"it is in the line already: {known}", ""
                if not known:
                    items.append({"state": "Next", "what": what, "thread": thread, "note": ""})
                new.append(known or len(items))
        elif not 1 <= n <= len(items):
            return f"there is no number {plain[0]}; the line has {len(items)}", ""
        elif verb == "now":
            problem = start(items, n, thread, said)
            if problem:
                return problem, ""
            chat(line=items[n - 1]["what"])
        elif verb == "word":
            if chat().get("line") == items[n - 1]["what"]:
                chat(line=tidy(plain[1]))
            items[n - 1]["what"] = tidy(plain[1])
        elif verb == "set":
            if plain[1] not in STATES or plain[1] == "now":
                return "the state is next, needs, unproven, done, parked or past; `now` is a command of its own", ""
            if plain[1] in SHOWN and len(plain) < 3:
                return f"say in a note {SHOWN[plain[1]]}", ""
            items[n - 1].update(state=STATES[plain[1]], note=tidy(" ".join(plain[2:])))
        elif verb == "move":
            if not said or not plain[1].isdigit() or not 1 <= int(plain[1]) <= len(items):
                return "give the new number and the person's words for it: move N TO --said \"...\"", ""
            items.insert(int(plain[1]) - 1, items.pop(n - 1))
            n = int(plain[1])
        file().parent.mkdir(parents=True, exist_ok=True)
        file().write_text(TOP + text(items), encoding="utf-8", newline="\n")
        rows = text(items).splitlines()
        return "", "\n".join(rows[i - 1] for i in (new if verb == "add" else [n]))


def main(argv):
    given = {}
    for name in ("--thread", "--said"):
        if name in argv:
            i = argv.index(name)
            given[name], argv = tidy(" ".join(argv[i + 1:i + 2])), argv[:i] + argv[i + 2:]
    verb, plain = (argv or [""])[0], argv[1:]
    if not file():
        sys.exit("there is no line here: it belongs to a claude.ai project, where chats share files. On a computer, memory-engine keeps the requests of each project")
    if verb == "show" and not plain:
        return print(text(read()).strip() or "the line is empty")
    if verb == "aside" and len(plain) == 1 and plain[0].strip():
        return print("Noted." if chat(aside=chat().get("message") or 0) else "this app doesn't say which chat this is; go on")
    if (verb, 1 if verb == "add" and plain else len(plain)) not in (("add", 1), ("now", 1), ("word", 2), ("set", 2), ("set", 3), ("move", 2)) or not all(p.strip() for p in plain):
        sys.exit(__doc__)
    problem, told = change(verb, plain, given.get("--thread", ""), given.get("--said", ""))
    return sys.exit(problem) if problem else print(told)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
