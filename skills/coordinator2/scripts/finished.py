#!/usr/bin/env python3
"""Which projects has the person stopped working on, and not had reviewed yet? Free: reads files, asks no model.

  finished.py                     projects quiet for three hours, longest first, or NOTHING
  finished.py mark NAME RESULT    RESULT is done or paused; paused comes back after a new message, done after five

A project is a folder in ~/Projects (or ESSENTIALS_PROJECTS_DIR), or a single chat that belongs to none and used a skill.
Three hours is the person's choice ("a couple hours after"). Breaks and nights are longer than that, so quiet
only means it is worth reading how the project ended.
"""
import collections
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
import history
from config import PROJECTS

QUIET_HOURS, LOOK_BACK, LONG_CHAT, NEW_AFTER_DONE = 3, 30, 10, 5
STATE = history.ROOT.parent / "skill-reviews" / "finished.json"


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"since": "2026-12-25", "seen": {}}  # older projects stay as they are


def when(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def projects():
    names = [p.name for p in PROJECTS.iterdir() if p.is_dir()] if PROJECTS.is_dir() else []
    known = re.compile(re.escape(PROJECTS.name) + r"[\\/]+(" + "|".join(map(re.escape, names)) + r")\b") if names else None
    found = {}
    for path in history.ROOT.glob("*/*.jsonl"):
        try:
            if time.time() - path.stat().st_mtime > LOOK_BACK * 86400:
                continue
            title, events = history.story(path)
            said = [e["ts"] for e in events if e["kind"] == "person" and e["ts"] and not e["text"].startswith("<")]
            if len(said) < 2:           # a thread with only its first message holds no corrections
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = collections.Counter(known.findall(text)) if known else {}
        name = hits.most_common(1)[0][0] if hits and hits.most_common(1)[0][1] > 20 else None
        if not name:
            if len(said) < LONG_CHAT or not history.skills_in(events):
                continue
            name = path.stem[:8]
        p = found.setdefault(name, {"last": "", "messages": 0, "chats": [], "title": title})
        p["last"] = max(p["last"], max(said))
        p["messages"] += len(said)
        p["chats"].append((max(said), path.stem[:8]))
    return found


def main():
    state, found = load(), projects()
    if len(sys.argv) == 4 and sys.argv[1] == "mark" and sys.argv[3] in ("done", "paused"):
        name = sys.argv[2]
        if name not in found:
            sys.exit(f"No project called {name}. Known: {', '.join(found)}")
        state["seen"][name] = {"last": found[name]["last"], "messages": found[name]["messages"], "result": sys.argv[3], "on": f"{datetime.now():%Y-%m-%d}"}
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
        return print(f"{name}: {sys.argv[3]}")
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    ready = []
    for name, p in found.items():
        hours = (datetime.now(timezone.utc) - when(p["last"])).total_seconds() / 3600
        seen = state["seen"].get(name, {})
        few = seen.get("result") == "done" and 0 <= p["messages"] - seen["messages"] < NEW_AFTER_DONE
        if hours >= QUIET_HOURS and p["last"] >= state["since"] and p["last"] > seen.get("last", "") and not few:
            ready.append((hours, name, p))
    for hours, name, p in sorted(ready, key=lambda r: -r[0]):
        chats = " ".join(c for _, c in sorted(p["chats"], reverse=True))
        print(f"{name} ({p['title']}): quiet for {hours:.0f} hours, {p['messages']} messages, chats newest first: {chats}")
    if not ready:
        print("NOTHING")


if __name__ == "__main__":
    main()
