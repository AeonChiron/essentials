#!/usr/bin/env python3
"""How big this chat is, and the one moment when Claude hears that a new chat costs less. Used by rules.py, route.py and cost.py.

Nobody has to look: rules.py calls this after every tool. Where the app keeps a record of the chat, the size is exact, from its
last line. A claude.ai project keeps none, so there the text of messages, tool calls and results is added up. That is an estimate.

The limit isn't a fixed number. It is worked out for each chat from its first call on, and again as it grows: cost.py finds the
smallest size at which an ordinary next part costs less in a new chat. What a chat starts with moves it most: 150,000 tokens for one
that began at 50,000, 240,000 for one that began at 87,000. No tokens go into this, only a few milliseconds.
"""
import json
import os
import re
import sys

import config
from config import SEEN, note_file, skill_enabled

START = 87_000          # tools, connectors, skills and instructions of a fresh chat in a project, read from its usage on 2026-12-30
AFTER = 150_000         # what a chat holds after a summary, from handoff's numbers
LETTERS = 3             # characters in one token, for a mix of text, code and JSON
STEP = 400              # thinking and wrapping around one call
PICTURE, MOST = 1_500, 30_000
AGAIN = 30_000          # tokens of growth after which the limit is worked out again
LEFT = 25               # tool steps of work left from which moving pays, about three messages
END = 400_000           # bytes of the record that surely hold its last answer, or its first


def log(sid):
    return SEEN / f"{sid}-size.log"


def letters(thing):
    """Characters Claude reads in this; a picture counts as its tokens."""
    if isinstance(thing, str):
        return len(thing)
    if isinstance(thing, dict):
        if thing.get("type") == "image" or "base64" in thing:
            return PICTURE * LETTERS
        return sum(len(str(k)) + letters(v) for k, v in thing.items())
    if isinstance(thing, (list, tuple)):
        return sum(map(letters, thing))
    return len(str(thing)) if thing is not None else 0


def add(sid, *things):
    """One line for each call, only ever added, because calls that run side by side write at the same moment."""
    SEEN.mkdir(parents=True, exist_ok=True)
    with open(log(sid), "a", encoding="ascii") as f:
        f.write(f"{STEP + sum(min(MOST, letters(t) // LETTERS) for t in things)}\n")


def summarized(sid):
    log(sid).write_text(f"={AFTER - START}\n", encoding="ascii")
    note_file(sid, open="", handoff="", guides=[], summaries=(note_file(sid).get("summaries") or 0) + 1)


def counted(sid):
    try:
        return START + sum(int(n) for n in re.findall(r"^=?(\d+)$", log(sid).read_text(encoding="ascii"), re.M))
    except OSError:
        return 0


def exact(path):
    """What the last answer in the record had read. 0 when the end of the file doesn't say."""
    with open(path, "rb") as f:
        f.seek(max(0, f.seek(0, 2) - END))
        lines = f.read().split(b"\n")
    for raw in reversed(lines):
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("subtype") == "compact_boundary":
            return AFTER
        if used(raw):
            return used(raw)
    return 0


def used(raw):
    """What one answer in the record had read; 0 for any other line."""
    try:
        r = json.loads(raw)
    except ValueError:
        return 0
    use = r["message"].get("usage") if isinstance(r, dict) and r.get("type") == "assistant" and not r.get("isSidechain") and isinstance(r.get("message"), dict) else None
    return sum(use.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) if isinstance(use, dict) else 0


def began(record):
    """The size of this chat at its first answer, which is what a new chat would start with too."""
    if not record or not os.path.isfile(record):
        return START
    with open(record, "rb") as f:
        return next(filter(None, map(used, f.read(END * 5).split(b"\n"))), START)


def limit(sid, tokens, record=""):
    """The best moment for this chat, from where it began and how fast it grew. 0: staying costs less all the way."""
    known = note_file(sid).get("limit") or {}
    if known and abs(tokens - known["at"]) < AGAIN:
        return known["limit"]
    sys.path.insert(0, str(config.SKILLS_DIR / "handoff" / "scripts"))
    import cost
    start = known.get("start") or began(record)
    try:
        steps = len(log(sid).read_text(encoding="ascii").splitlines())
    except OSError:
        steps = 0
    grew = (tokens - start) / steps if steps >= 20 and tokens > start else cost.GROWTH
    best = cost.best_moment(start, grew)
    note_file(sid, limit={"at": tokens, "start": start, "limit": best})
    return best


def now(sid, record=""):
    return exact(record) if record and os.path.isfile(record) else counted(sid)


def way():
    return ("Load the handoff skill and follow \"In a claude.ai project\": the coordinator opens the new thread." if config.in_project()
            else "Load the handoff skill and open the new chat.")


def alert(sid, record=""):
    """Once for each time a chat grows past the limit. Empty at any other moment, and when they chose to stay."""
    choice = config.new_work(sid)
    if choice == "stay" or not skill_enabled(sid, "handoff") or note_file(sid).get("open"):
        return ""
    tokens = now(sid, record)
    best = limit(sid, tokens, record)
    if not best or tokens < best:
        return ""
    import route
    import user_prompt as up
    if not up.first_time(f"{sid}-size-{note_file(sid).get('summaries') or 0}"):
        return ""
    about = f"{'about ' if not (record and os.path.isfile(record)) else ''}{round(tokens / 1000)}k tokens"
    note_file(sid, open=about, handoff=about)
    move = "ask the person in one short question whether the rest moves to a new chat" if choice == "ask" else "hand the rest off now. " + way()
    return (f"Handoff moment: this chat is at {about}. For this chat, that is where a new one starts to cost less. Finish the step you are on and save it. "
            f"If more than about {LEFT} tool steps of work are left, {move} "
            f"With less left, finish it here. Anything new they ask for goes to a new chat. Record which it was: {route.command(sid, 'handed')} \"the new chat, or why none is needed\". "
            "Tell the person in one line.")


def reminder(sid):
    """With a new message in a project chat that is past the limit; elsewhere user_prompt.py says it."""
    big = note_file(sid).get("open")
    if not big or not skill_enabled(sid, "handoff") or config.new_work(sid) == "stay":
        return ""
    return f"This chat is at {big} or more. If this message starts something new, it goes to a new chat first: {way()}"
