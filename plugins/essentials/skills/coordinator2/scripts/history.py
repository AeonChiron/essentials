#!/usr/bin/env python3
"""Read Codex chats back, from the record the hooks keep: what the person said, and which skills were in play.

  history.py list [--days N] [words...]     find a project's chats
  history.py show SESSION [SESSION...]      the story of one or more chats
  history.py show SESSION --message N       one message in full, with the answer before it

SESSION is a session id (or its first characters), a .jsonl path, or "current".
Read-only. Standard library only.

Only words the person really typed are shown as theirs. Subagent reports, task
notices, hooks and loaded skill texts are also stored as "user" records, so they
are filtered by origin. Messages typed while Claude was working are stored as
"queued_command" attachments (idea from TerenceBristol/claude-improve, MIT).
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
import host  # noqa: E402,F401  where Codex keeps the record of the chats
ROOT = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"

NOISE = re.compile(r"<(system-reminder|local-command-\w+|task-notification)\b.*?</\1>", re.S)
SKILL_PATH = re.compile(r"[\\/]+skills[\\/]+(?:synced[\\/]+[^\\/\s\"']+[\\/]+)?([\w.-]+)[\\/]+(?:SKILL\.md|references|scripts|templates)")
WRITES = re.compile(r">\s*\S|sed -i|\bcp\b|\bmv\b|\brm\b|write_text|\.write\(|Set-Content|Out-File|Copy-Item|Move-Item")
# Long unbroken strings are usually sign-in codes or keys. They never need repeating.
SECRET = re.compile(r"(?<![\w/\\.-])[A-Za-z0-9_\-#+=]{40,}(?![\w/\\.-])")
REFUSED = "The user doesn't want to"


def records(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def clean(text):
    text = NOISE.sub("", text)
    name = re.search(r"<command-name>/?([^<]*)</command-name>", text)
    if name:
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        text = f"/{name[1]} {args[1] if args else ''}"
    return SECRET.sub("[long code hidden]", text).strip()


def short_skill(name):
    return name.lstrip("/").split(":")[-1]


def story(path):
    """Return the events of one chat, in order, plus its title."""
    events, title, before, asked, seen = [], "", "", {}, set()

    def add(kind, ts, text, **more):
        events.append(dict(kind=kind, ts=ts or "", text=text, **more))

    def person(ts, raw, midway=False):
        text = clean(raw)
        if not text or text.startswith("Another Claude session sent a message"):
            return
        if text.startswith("[Request interrupted"):
            return add("stopped", ts, "the person stopped GPT")
        # The same words can be stored twice: when queued, then when delivered.
        if midway:
            seen.add(text)
        elif text in seen:
            return seen.discard(text)
        add("person", ts, text, before=before, midway=midway)

    for r in records(path):
        kind, ts = r.get("type"), r.get("timestamp")
        if kind == "custom-title":
            title = r.get("customTitle") or title
        elif kind == "ai-title":
            title = title or r.get("aiTitle", "")
        if r.get("isSidechain"):
            continue

        if kind == "attachment":
            a = r.get("attachment") or {}
            if a.get("type") == "queued_command" and a.get("commandMode") == "prompt" \
                    and (a.get("origin") or {}).get("kind", "human") == "human":
                person(ts, text_of(a.get("prompt")), midway=True)

        elif kind == "user":
            content = (r.get("message") or {}).get("content")
            raw = text_of(content)
            if r.get("isCompactSummary"):
                add("note", ts, "(the chat was summarized here to save space)")
                continue
            if isinstance(content, list):
                for b in content:
                    if not isinstance(b, dict) or b.get("type") != "tool_result":
                        continue
                    out = text_of(b.get("content"))
                    tool = asked.get(b.get("tool_use_id"))
                    if tool:
                        add("person", ts, f"[answered a question] {out}", before=before, midway=False)
                    elif out.startswith(REFUSED):
                        add("stopped", ts, "the person refused a step: " + out[:300])
            if raw.startswith("Base directory for this skill:"):
                add("skill", ts, short_skill(re.split(r"[\\/]", raw.split("\n", 1)[0].rstrip("\\/ "))[-1]), how="loaded")
            elif not r.get("isMeta") and (r.get("origin") or {}).get("kind", "human") == "human":
                person(ts, raw)

        elif kind == "assistant":
            for b in (r.get("message") or {}).get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    before = b["text"].strip()
                if b.get("type") != "tool_use":
                    continue
                name, inp = b.get("name", ""), b.get("input") or {}
                if name in ("AskUserQuestion", "ExitPlanMode"):
                    asked[b.get("id")] = name
                elif name == "Skill":
                    pass  # its text arrives as a "Base directory" record
                else:
                    blob = str(inp.get("file_path") or inp.get("command") or "")
                    how = "opened"
                    if name in ("Edit", "Write"):
                        how = "changed"
                    elif name in ("Bash", "PowerShell") and WRITES.search(blob):
                        how = "maybe changed"  # a command that names the skill and writes something
                    for m in SKILL_PATH.finditer(blob):
                        if not re.search(r"(?i)scratchpad|[\\/]temp[\\/]|node_modules", blob[max(0, m.start() - 160):m.start()]):
                            add("skill", ts, m[1], how=how)
    return title, events


def skills_in(events):
    used = {}
    for e in events:
        if e["kind"] == "skill":
            c = used.setdefault(e["text"], {"loaded": 0, "opened": 0, "changed": 0, "maybe changed": 0})
            c[e["how"]] += 1
    return used


def summary(used):
    parts = []
    for name, c in sorted(used.items(), key=lambda x: -x[1]["loaded"]):
        parts.append(f"{name} ({', '.join(f'{k} x{v}' for k, v in c.items() if v)})")
    return "; ".join(parts) or "none"


def find(session):
    if session == "current":
        session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        if not session:
            sys.exit("No current session id. Use: history.py list")
    if session.endswith(".jsonl") and Path(session).is_file():
        return Path(session)
    hits = list(ROOT.glob(f"*/{session}*.jsonl"))
    if len(hits) != 1:
        sys.exit(f"{len(hits)} chats match '{session}'. Use: history.py list")
    return hits[0]


def clock(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return "?"


def cut(text, head, tail):
    if len(text) <= head + tail + 60:
        return text
    return f"{text[:head]}\n[... {len(text) - head - tail} characters cut ...]\n{text[-tail:]}"


def cmd_list(args):
    limit = time.time() - args.days * 86400
    files = [p for p in ROOT.glob("*/*.jsonl") if p.stat().st_mtime > limit]
    shown = 0
    for p in sorted(files, key=lambda p: -p.stat().st_mtime):
        title, events = story(p)
        said = [e["text"] for e in events if e["kind"] == "person"]
        if not said:
            continue
        hay = " ".join([title, p.parent.name, *said]).lower()
        if not all(w.lower() in hay for w in args.words):
            continue
        shown += 1
        print(f"{p.stem[:8]}  {clock(max(e['ts'] for e in events))}  {title or '(no title)'}")
        print(f"          {len(said)} messages. First: {' '.join(said[0].split())[:110]}")
        print(f"          skills: {summary(skills_in(events))}")
    print(f"{shown} chats from the last {args.days} days.")


def cmd_show(args):
    for s in args.sessions:
        path = find(s)
        title, events = story(path)
        people = [e for e in events if e["kind"] == "person"]
        if args.message:
            if not 1 <= args.message <= len(people):
                sys.exit(f"This chat has {len(people)} messages.")
            e = people[args.message - 1]
            print(f"GPT, JUST BEFORE:\n{e['before'] or '(nothing)'}\n\nMESSAGE {args.message}, {clock(e['ts'])}:\n{e['text']}")
            continue
        print(f"# {title or path.stem}\nchat: {path.stem}\nskills: {summary(skills_in(events))}\n")
        n, last = 0, None
        for e in events:
            if e["kind"] == "person":
                n += 1
                print(f"\n[{n}] {clock(e['ts'])}{' (typed while GPT was working)' if e['midway'] else ''}")
                if e["before"] and e["before"] != last:
                    print("  GPT had said: ..." + " ".join(e["before"][-args.before:].split()))
                last = e["before"]
                print("  PERSON: " + cut(e["text"], 1500, 700).replace("\n", "\n  "))
            elif e["kind"] == "skill":
                line = f"  - skill {e['how']}: {e['text']}"
                if line != last:
                    print(line)
                last = line
            else:
                print(f"  - {e['text']}")
        print()


def main():
    p = argparse.ArgumentParser(description="Read Codex chats back.")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("list")
    a.add_argument("words", nargs="*")
    a.add_argument("--days", type=int, default=14)
    b = sub.add_parser("show")
    b.add_argument("sessions", nargs="+")
    b.add_argument("--message", type=int)
    b.add_argument("--before", type=int, default=350, help="characters of GPT's last answer to show")
    args = p.parse_args()
    (cmd_list if args.cmd == "list" else cmd_show)(args)


if __name__ == "__main__":
    main()
