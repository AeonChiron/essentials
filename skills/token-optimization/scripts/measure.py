#!/usr/bin/env python3
"""Where the tokens of Claude Code chats went, from the records on this PC. Only sizes are read out, never text.

    measure.py --days 7                       every chat of the last 7 days
    measure.py --chat self                    this chat (or part of a chat's id)
    measure.py --from 2026-12-20 --to 2026-12-27
    add --json for the raw numbers

Costs are weighted with public API list prices, checked 2026-12-26. They show what weighs most; they are not a bill, and
Anthropic doesn't publish how plan limits are counted. Sizes of text are estimates (3.6 characters for a token); the
totals are the real counts Claude Code recorded.
"""
import argparse
import base64
import collections
import json
import math
import os
import re
import struct
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
from config import log_error  # noqa: E402

# dollars for a million tokens: new text, and what a reread costs against it
PRICES = (("fable", 8, .025), ("mythos", 8, .025), ("opus", 4, .05), ("sonnet", 2, .05), ("haiku", .1, .1))
HOUR, FIVE, ANSWER = 2, 1.25, 5     # storing for an hour, for five minutes, and writing, against new text
LETTERS = 3.6

FAMILY = (("git", r"\bgit\b"), ("tests and builds", r"\b(pytest|vitest|jest|npm (run|test|i|install|ci)|npx|tsc|cargo|playwright|eslint|ruff|pip3? install)\b"),
          ("film and sound (ffmpeg)", r"ffmpeg|ffprobe"), ("own scripts (python, node)", r"\b(python3?|py|node)\b"),
          ("reading files (cat, sed)", r"\b(cat|sed|head|tail|Get-Content)\b"), ("searching and listing", r"\b(ls|find|grep|rg|du|wc|Get-ChildItem)\b"))


def price(model):
    return next(((p * 1e-6, r) for name, p, r in PRICES if name in str(model)), (4e-6, .05))


def picture(source):
    """Visual tokens: one for each block of 28 by 28 pixels, up to 4,784."""
    try:
        head = source["data"][:160_000]
        b = base64.b64decode(head[:len(head) // 4 * 4])
        w = h = 0
        if b[:4] == b"\x89PNG":
            w, h = struct.unpack(">II", b[16:24])
        elif b[:2] == b"\xff\xd8":
            i = 2
            while i < len(b) - 9:
                if b[i] != 255:
                    i += 1
                elif 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", b[i + 5:i + 9])
                    break
                else:
                    i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
        if w and h:
            s = min(1, 2576 / max(w, h))
            return min(4784, math.ceil(w * s / 28) * math.ceil(h * s / 28))
    except Exception:
        log_error("measure.py: size of a picture")
    return 1500


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def tool(name, args):
    if name in ("Bash", "PowerShell"):
        command = str(args.get("command", ""))
        return "output: " + next((n for n, p in FAMILY if re.search(p, command)), "other commands")
    if name.startswith("mcp__"):
        return "output: connectors and app tools"
    return {"Read": "output: files read", "WebFetch": "output: web pages", "WebSearch": "output: web pages"}.get(name, "output: other tools")


class Count:
    def __init__(self):
        self.steps = self.said = self.summaries = self.chats = self.sizes = 0
        self.tokens = collections.Counter()
        self.cost = collections.Counter()
        self.content = collections.defaultdict(lambda: [0, 0.0, 0.0])
        self.tools = collections.Counter()
        self.calls = set()


def chat(path, start, end, total):
    helper = f"{os.sep}subagents{os.sep}" in path
    calls, names, seen, items = {}, {}, set(), []
    before = last_time = None
    summary, order = False, 0
    unit, reread = 4e-6, .05

    def settle():
        for kind, size, at in items:
            c = total.content[kind]
            c[0] += 1
            c[1] += size
            c[2] += size * unit * ((ANSWER if kind.startswith("written") else 0) + (FIVE if helper else HOUR) + reread * max(0, order - at))
        items.clear()

    with open(path, "rb") as f:
        for line in f:
            if not (b'"type":"assistant"' in line or b'"type":"user"' in line[:4000] or b"compact_boundary" in line[:4000]):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if not isinstance(d, dict) or d.get("uuid") in seen or (d.get("isSidechain") and not helper) or not d.get("timestamp"):
                continue
            seen.add(d.get("uuid"))
            t, inside = when(d["timestamp"]), start <= when(d["timestamp"]) < end
            if d.get("subtype") == "compact_boundary":
                settle()
                summary = True
                total.summaries += inside
                continue
            m = d.get("message") or {}
            if d.get("type") == "assistant":
                if str(m.get("model", "")).startswith("<") or not m.get("id"):
                    continue
                u = m.get("usage") or {}
                if m["id"] not in calls:
                    calls[m["id"]] = 0
                    unit, reread = price(m.get("model"))
                    cached, stored, plain = (u.get(k) or 0 for k in ("cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens"))
                    detail = u.get("cache_creation") or {}
                    five = detail.get("ephemeral_5m_input_tokens") or 0
                    new = (plain + five * FIVE + (stored - five) * HOUR) * unit
                    size = cached + stored + plain
                    gap = (t - last_time).total_seconds() / 60 if last_time else 0
                    if before is None:
                        kind = "starting a chat"
                    elif summary:
                        kind = "after a summary"
                    elif before - cached > 5000:
                        kind = "back after a long break" if gap > (5 if helper else 60) else "cache lost for another reason"
                    else:
                        kind = "new text"
                    # a record copied from an older chat was already counted there
                    if inside and m["id"] not in total.calls:
                        total.calls.add(m["id"])
                        total.steps += 1
                        total.sizes += size
                        total.tokens.update(reread=cached, new=stored + plain)
                        total.cost.update({"rereading the chat": cached * reread * unit, kind: new})
                        calls[m["id"]] = 1
                    before, summary, order = size, False, order + 1
                last_time = t
                out = u.get("output_tokens") or 0
                if calls[m["id"]] and out > calls[m["id"]] - 1:
                    more = out - (calls[m["id"]] - 1)
                    total.tokens["written"] += more
                    total.cost["writing and thinking"] += more * ANSWER * unit
                    calls[m["id"]] = out + 1
                for b in m.get("content") or []:
                    if b.get("type") == "tool_use":
                        names[b["id"]] = tool(b.get("name", ""), b.get("input") or {})
                        if inside:
                            total.tools[m["id"]] += 1
                            kind = {"Write": "files", "Edit": "files", "Bash": "commands and scripts", "PowerShell": "commands and scripts"}.get(b.get("name"), "other calls")
                            items.append(("written: " + kind, len(json.dumps(b.get("input"), ensure_ascii=False)) / LETTERS, order))
                    elif b.get("type") == "text" and inside:
                        items.append(("written: answers", len(b["text"]) / LETTERS, order))
            elif d.get("type") == "user" and inside:
                content = m.get("content")
                for b in [{"type": "text", "text": content}] if isinstance(content, str) else content or []:
                    if b.get("type") == "text":
                        x = b["text"]
                        if x.startswith("Base directory for this skill"):
                            kind = "skills opened"
                        elif d.get("isCompactSummary"):
                            kind = "summaries"
                        elif d.get("isMeta") or x.lstrip().startswith("<"):
                            kind = "automatic notes"
                        else:
                            kind = "the person's words"
                            total.said += not helper
                        items.append((kind, len(x) / LETTERS, order))
                    elif b.get("type") == "image":
                        items.append(("pictures", picture(b.get("source") or {}), order))
                    elif b.get("type") == "tool_result":
                        parts = b.get("content") or ""
                        letters = 0
                        for q in [{"type": "text", "text": parts}] if isinstance(parts, str) else parts:
                            if q.get("type") == "text":
                                letters += len(q["text"])
                            elif q.get("type") == "image":
                                items.append(("pictures", picture(q.get("source") or {}), order))
                        items.append((names.get(b.get("tool_use_id"), "output: other tools"), letters / LETTERS, order))
    settle()
    total.chats += any(calls.values()) and not helper


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--days", type=float, default=7)
    p.add_argument("--chat")
    p.add_argument("--from", dest="start")
    p.add_argument("--to", dest="end")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    now = datetime.now(timezone.utc)
    day = lambda s: datetime.fromisoformat(s).astimezone(timezone.utc)
    end = day(a.end) if a.end else now
    start = day(a.start) if a.start else datetime(2020, 1, 1, tzinfo=timezone.utc) if a.chat else end - timedelta(days=a.days)

    root = os.path.abspath(os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects"))
    if os.name == "nt":
        root = "\\\\?\\" + root       # these paths can pass 260 characters
    wanted = os.environ.get("CLAUDE_CODE_SESSION_ID", "") if a.chat == "self" else a.chat
    if a.chat and not wanted:
        p.error("this chat's id was not found; give part of it with --chat")
    files = [os.path.join(folder, n) for folder, _, names in os.walk(root) for n in names if n.endswith(".jsonl")]
    files = [f for f in files if os.path.getmtime(f) >= start.timestamp() and (not wanted or wanted in f)]
    total = Count()
    for f in sorted(files, key=os.path.getmtime):
        chat(f, start, end, total)
    if not total.steps:
        sys.exit("no steps found in that time")

    cost = sum(total.cost.values())
    one_tool = sum(1 for n in total.tools.values() if n == 1)
    size = total.sizes / total.steps
    if a.json:
        print(json.dumps({"from": start.isoformat(), "to": end.isoformat(), "chats": total.chats, "steps": total.steps, "messages": total.said,
                          "summaries": total.summaries, "average_size": round(size), "one_tool_steps": one_tool, "tokens": dict(total.tokens),
                          "dollars": {k: round(v, 4) for k, v in total.cost.items()},
                          "content": {k: [v[0], round(v[1]), round(v[2], 4)] for k, v in total.content.items()}}))
        return
    said = max(1, total.said)
    print(f"{total.chats} chats, {total.said} messages from the person, {total.steps:,} steps ({total.steps / said:.0f} a message)")
    print(f"average chat size at a step: {size / 1e3:.0f}k tokens | summaries: {total.summaries} | steps with one tool only: {one_tool / total.steps:.0%}")
    read = total.tokens["reread"] / max(1, total.tokens["reread"] + total.tokens["new"])
    print(f"read from the cache: {read:.0%} of what goes in | weight of a message: {cost / said * 100:.0f} (list price in cents)\n\nWhat it went to:")
    for k, v in total.cost.most_common():
        print(f"  {v / cost:6.1%}  {k}")
    print("\nWhat filled the chats (storing, rereading and writing it, as a share of everything; the rest is the start of each chat, thinking and rebuilding):")
    for k, (n, size, v) in sorted(total.content.items(), key=lambda x: -x[1][2])[:14]:
        print(f"  {v / cost:6.1%}  {k:36s} {n:6,} times, {size / max(1, n):7,.0f} tokens each")


if __name__ == "__main__":
    main()
