#!/usr/bin/env python3
"""Codex's chat records and usage limits, in the form agentbudget's budget.py and handoff's cost.py read them.

    python -I meter.py      the newest reading: percent used of the 5-hour limit and of the week, and when they reset

Codex saves every chat in CODEX_HOME/sessions. After each answer it notes the tokens used and, on a ChatGPT plan, how much
of the 5-hour and weekly limits is used. OpenAI gives these files no fixed form (hooks guide), so what can't be read is left
out. Credits: learn.chatgpt.com/docs/pricing, read 2026-12-27.
"""
import collections
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
import host

# credits per million tokens: input, cached input, output
RATES = {"gpt-6.3-astra": (200, 10, 1000), "gpt-6.2-astra": (200, 10, 1000), "gpt-6-astra": (250, 25, 1250),
         "gpt-6.2-sol": (50, 2.5, 250), "gpt-6.1-sol": (50, 2.5, 250), "gpt-6-sol": (50, 5, 250),
         "gpt-6.1-terra": (25, 1.25, 125), "gpt-6-luna": (2.5, .25, 12.5),
         "gpt-5.6-sol": (125, 12.5, 750), "gpt-5.6-terra": (50, 5, 300), "gpt-5.6-luna": (5, .5, 30)}
FAMILY = {"astra": "gpt-6.3-astra", "sol": "gpt-6.2-sol", "terra": "gpt-6.1-terra", "luna": "gpt-6-luna"}      # a plan's short names
MAIN = "gpt-6.3-astra"      # when a chat's model isn't known
FIVE_HOURS, WEEKLY = 300, 10080      # minutes


def price(model, prompt=0):
    """In the form budget.py reads: input, two kinds of cache write, cache read, output."""
    r = RATES.get(FAMILY.get(model, model))
    return r and (r[0], r[0], r[0], r[1], r[2])


PRICE = {f: price(f) for f in FAMILY}


def credits(model, u):
    r = RATES.get(model) or RATES[MAIN]
    all_in, cached = u.get("input_tokens") or 0, u.get("cached_input_tokens") or 0
    return ((all_in - cached) * r[0] + cached * r[1] + (u.get("output_tokens") or 0) * r[2]) / 1e6


def this_chat():
    return host.SESSION or "none"


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def files(days):
    root = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    cut = dt.datetime.now().timestamp() - days * 86400
    return [p for p in root.rglob("rollout-*.jsonl") if p.stat().st_mtime >= cut]


def read(path):
    """(chat id, is it a helper, [(time, model, tokens)], [(time, limits)]) of one record."""
    chat, helper, model, total, calls, limits = None, False, MAIN, None, [], []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not any(k in line for k in ('"session_meta"', '"turn_context"', '"token_count"')):
                continue
            try:
                j = json.loads(line)
                kind, p = j.get("type"), j["payload"]
                if kind == "session_meta" and chat is None:        # a forked helper's record holds its parent's too, further down
                    chat, helper = p.get("session_id") or p["id"], p.get("thread_source") == "subagent"
                elif kind == "turn_context":
                    model = p.get("model") or model
                elif p.get("type") == "token_count":
                    t, info = when(j["timestamp"]), p.get("info") or {}
                    if p.get("rate_limits"):
                        limits.append((t, p["rate_limits"]))
                    now = (info.get("total_token_usage") or {}).get("total_tokens")
                    if now != total and info.get("last_token_usage"):      # the same total again is only a new limit reading
                        total = now
                        calls.append((t, model, info["last_token_usage"]))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return chat, helper, calls, limits


def window(limits, minutes):
    """(percent used, reset time) of the window of this length, or None."""
    for key in ("primary", "secondary"):
        w = limits.get(key) or {}
        if w.get("window_minutes") == minutes and w.get("resets_at") and w.get("used_percent") is not None:
            return w["used_percent"], dt.datetime.fromtimestamp(w["resets_at"], dt.timezone.utc)


def unit(model=None):
    """Credits for one new token of input, with this model or the one this chat runs on."""
    if not model:
        calls = next((read(p)[2] for p in files(14) if this_chat() in p.name), [])
        model = calls[-1][1] if calls else MAIN
    return (RATES.get(model) or RATES[MAIN])[0] / 1e6


def history(days=14, chats=None):
    """As budget.py's: turns (time, credits, record), limit readings, and each helper's turns. Fills chats, when given, with
    each main chat's turns: n -> (prompt size, credits at this chat's model, model)."""
    rows, meters, agents, mine = [], set(), collections.defaultdict(dict), unit() if chats is not None else 0
    for path in files(days):
        chat, helper, calls, limits = read(path)
        if not chat:
            continue
        # budget.py knows this chat and its helpers by words in the path, so a helper's record gets a name that says both
        name = f"{chat}{os.sep}subagents{os.sep}{path.name}" if helper else str(path)
        for n, (t, model, u) in enumerate(calls):
            spent = credits(model, u)
            rows.append((t, spent, name))
            if helper:
                agents[name][n] = (t, model, spent)
            elif chats is not None and u.get("input_tokens"):
                chats.setdefault(name, {})[n] = (u["input_tokens"], spent * mine / unit(model), model)
        meters.update((t, *w) for t, got in limits if (w := window(got, FIVE_HOURS)))
    return rows, meters, agents


def point_value(rows, meters):
    """Credits that one percent of the 5-hour limit has bought, and every reading behind it (the highest is the cleanest).

    Use in ChatGPT or on another computer moves the same limit without a record here, which makes a percent look too cheap. A
    5-hour window holds many messages, so under 1 credit a percent is taken as not known. Set by Claude, because OpenAI
    publishes no value for it."""
    per = [sum(r[1] for r in rows if e - dt.timedelta(hours=5) <= r[0] <= at) / pc for at, pc, e in meters if pc >= 5]
    if max(per, default=0) < 1:
        sys.exit("No reading on this PC yet that turns credits into percent of the limit. It takes a moment with 5% or more of a "
                 "5-hour window used, mostly by Codex on this PC, on a ChatGPT plan. Plan without a forecast, and say so.")
    return max(per), per


def readings(days=14):
    return sorted(((t, got) for p in files(days) for t, got in read(p)[3]), key=lambda x: x[0])


def week():
    """Percent of the week that one percent of the 5-hour limit takes, from how the two moved together; None when too little is seen."""
    seen = collections.defaultdict(list)
    for _, got in readings():
        a, b = window(got, FIVE_HOURS), window(got, WEEKLY)
        if a and b:
            seen[a[1], b[1]].append((a[0], b[0]))
    five = sum(max(x[0] for x in v) - min(x[0] for x in v) for v in seen.values())
    seven = sum(max(x[1] for x in v) - min(x[1] for x in v) for v in seen.values())
    return seven / five if five >= 50 and seven else None


def main():
    got = readings()
    last = next(((t, x) for t, x in reversed(got) if window(x, FIVE_HOURS) or window(x, WEEKLY)), None)
    if not last:
        sys.exit("No 5-hour or weekly limit in Codex's records. Ask the person for the lines /status shows.")
    t, limits = last
    now = dt.datetime.now(dt.timezone.utc)
    print(f"Read {max(0, (now - t).total_seconds() / 60):.0f} min ago, from Codex's record:")
    for name, minutes in (("5-hour limit", FIVE_HOURS), ("Week", WEEKLY)):
        w = window(limits, minutes)
        if w:
            used, reset = w
            print(f"  {name}: it has reset since" if reset <= now else
                  f"  {name}: {used:g}% used, resets {reset.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    share = week()
    if share:
        print(f"  A full 5-hour window takes about {share * 100:.0f}% of the week.")


if __name__ == "__main__":
    main()
