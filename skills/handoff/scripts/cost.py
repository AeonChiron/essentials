#!/usr/bin/env python3
"""Is it cheaper to stay in this chat, to open one new chat, or to split the work over several?

--work   messages of work left in total; count a long job as one message for every 9 steps
--read   thousands of tokens this chat already holds and each new chat would have to read again
--either thousands of tokens that must be read whichever way is chosen (default 0)
--parts  how many parts could run side by side in their own chats (default 1)
--both   how many of the messages touch every part, such as notes on a whole cut (default 0)
--size   size of this chat in thousands of tokens; found by itself when left out

To look ahead over a plan, give --steps in place of --work:
--steps  the open steps in order, each small, medium or long (about 1, 3 or 10 messages of work), or a number of messages
--used   percent of the 5-hour limit used now
--week   percent of the week used now
--factor points really used divided by points forecast, once steps are done (default 1)

The look-ahead is corrected by itself: the past chats on this PC show how far this estimate was off for
this model, read with agentbudget's budget.py. It prints what is likely, and what 8 in 10 such chats stayed under.

Prices, sizes and the model of a chat come from references/numbers-and-sources.md.
"""
import argparse
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
from config import HOME, log_error  # noqa: E402

REREAD, WRITE, ANSWER = .05, 2, 5              # against one new token of input, Opus 5.6, one-hour cache
SHARED, FRESH = 41e3, 48e3                     # the start of a new chat: already cached, new
LIMIT, AFTER, NEW_AFTER = 365e3, 155e3, 107e3  # where the app summarizes, size after it, new tokens in it
STEPS, GROWTH, SAID = 9, 4e3, 1e3              # steps per message; new and written tokens per step
DOLLARS, POINT, WEEK = 4e-6, .72, .13          # per unit; per 1% of the 5-hour limit; weekly % per that 1%
TIE = .05                                      # a smaller difference is inside the error of this estimate
SIZES = {"small": 1, "medium": 3, "long": 10}  # messages of work in one step of a plan
NEW_FROM, SPARE = 150e3, 5                     # smallest chat worth leaving between steps; points of a window kept free
GUESS = (.6, .8, 1, 1.2, 1.4)                  # the work left is a guess, and a summary just before or after the end changes a lot


def work(size, steps):
    """Cost of so many steps in a chat of this size, and its size afterwards."""
    cost = 0
    for _ in range(round(steps)):
        size += GROWTH
        if size > LIMIT:
            cost += size * REREAD + 8e3 * ANSWER + NEW_AFTER * WRITE
            size = AFTER
        cost += size * REREAD + GROWTH * WRITE + SAID * ANSWER
    return cost, size


def new_chat(read):
    return SHARED * REREAD + (FRESH + read) * WRITE, SHARED + FRESH + read


def ways(size, messages, read, parts=1, both=0, either=0):
    """Average cost of each way of working, over a range around the work that is left."""
    runs = [one_guess(size, messages * g, read, parts, both * g, either) for g in GUESS]
    return {name: sum(r[name] for r in runs) / len(runs) for name in runs[0]}


def one_guess(size, messages, read, parts, both, either):
    steps = messages * STEPS
    hand_over = 3 * (size * REREAD + SAID * ANSWER)
    out = {"stay": either * WRITE + work(size + either, steps)[0]}
    start, begin = new_chat(read + either)
    out["one new chat"] = hand_over + start + work(begin, steps)[0]
    if parts > 1:
        each, end = work(begin, steps / parts)
        look = both * (8e3 * WRITE + 500 * ANSWER + (begin + end) / 2 * REREAD)
        out[f"{parts} chats side by side"] = hand_over + parts * (start + each + look) + 2 * size * REREAD
    return out


def best_moment(start=SHARED + FRESH, growth=GROWTH, again=(15e3, 40e3)):
    """The smallest size at which an ordinary next part costs less in a new chat, for a chat that began at `start` tokens and
    grows by `growth` for each step. 0 when staying always costs less, because the app summarizes first."""
    global FRESH, GROWTH
    before = FRESH, GROWTH
    try:
        FRESH, GROWTH = max(5e3, start - SHARED), min(12e3, max(1e3, growth))
        for size in range(100_000, int(LIMIT) + 1, 10_000):
            if sum(1 - r["one new chat"] / r["stay"] for m in (3, 6, 12) for r in (ways(size, m, read) for read in again)) / (3 * len(again)) > TIE:
                return size
    finally:
        FRESH, GROWTH = before
    return 0


def learned():
    """(likely, safe, point, how): real cost of past chats on this PC divided by this estimate of it,
    for the model of this chat, and what one point has bought. (1, 1, POINT, why) where it can't be read.
    Replayed on 43 chats this took the typical error from 40% to 17%."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agentbudget" / "scripts"))
        import budget
        chats = {}
        rows, meters, _ = budget.history(chats=chats)
        mine, past = None, []
        for f, calls in chats.items():
            v = list(calls.values())
            family = next((k for k in ("opus", "sonnet", "fable", "haiku") if k in v[-1][2]), None)
            if budget.this_chat() in f:
                mine = family
            elif family and len(v) >= 10:
                ratio = sum(x[1] for x in v) / (work(v[0][0], len(v))[0] * DOLLARS)
                past.append((os.path.getmtime(f), family, ratio))
        same = [r for _, family, r in sorted(past) if family == mine]
        ratios = (same if len(same) >= 5 else [r for _, _, r in sorted(past)])[-20:]
        if len(ratios) < 5:
            return 1, 1, budget.point_value(rows, meters)[0], "too few past chats to correct it"
        how = f"corrected by {len(ratios)} past {mine if len(same) >= 5 else 'any-model'} chats"
        return budget.rank(ratios, .5), budget.rank(ratios, .8), budget.point_value(rows, meters)[0], how
    except (ImportError, OSError, ValueError, AttributeError) as e:
        log_error("cost.py: past chats")
        return 1, 1, POINT, f"not corrected, history not read: {type(e).__name__}"


def ahead(size, steps, read, used, factor=1, point=POINT):
    """One row for each step: (messages, opens a new chat, points, window it lands in, percent used after it)."""
    rows, at, window = [], used, 1
    for i, messages in enumerate(steps):
        new, cost = False, 0
        if size >= NEW_FROM:
            c = ways(size, sum(steps[i:]), read)
            new = c["one new chat"] < c["stay"] * (1 - TIE)
        if new:
            cost = 3 * (size * REREAD + SAID * ANSWER)
            start, size = new_chat(read)
            cost += start
        done, size = work(size, messages * STEPS)
        points = (cost + done) * DOLLARS / point * factor
        if at + points > 100 - SPARE and at:
            window, at = window + 1, 0
        at += points
        rows.append((messages, new, points, window, at))
    return rows


def forecast(size, names, a):
    try:
        steps = [SIZES.get(n) or float(n) for n in names]
    except ValueError:
        sys.exit(f"--steps takes small, medium, long or a number of messages, not: {', '.join(names)}")
    likely, safe, point, how = learned()
    rows = ahead(size, steps, a.read * 1e3, a.used, a.factor * likely, point)
    print(f"Now: {a.used:g}% of the 5-hour limit used. This chat: {size / 1e3:.0f}k tokens. Rough, {how}.")
    for i, (name, (_, new, points, window, at)) in enumerate(zip(names, rows), 1):
        notes = ["NEW CHAT first"] * new + [f"window {window}"] * (window > 1) + ["too big for one window, split it"] * (points > 100 - SPARE)
        print(f"  {i:2d}. {name:8s} +{points:.0f} -> {at:.0f}%  {', '.join(notes)}".rstrip())
    now = sum(r[3] == 1 for r in rows)
    print(f"This window: {f'steps 1-{now}' if now else 'no step fits, start after the reset'}"
          f"{f', ending near {rows[now - 1][4]:.0f}%' if now else ''}.")
    total = sum(r[2] for r in rows)
    week = "" if a.week is None else f", from {a.week:g}% to {a.week + total * WEEK:.0f}% used"
    upto = "" if safe <= likely else f", up to {total * safe / likely:.0f} (8 in 10 past chats stayed under that)"
    print(f"Whole list: about {total:.0f} points{upto}, over {rows[-1][3]} window(s), {total * WEEK:.0f}% of the week{week}.")
    if a.week is not None and a.week + total * WEEK > 100:
        print("THE WEEK RUNS OUT before the list is done.")


def this_chat():
    """From the chat's record; in a claude.ai project, which keeps none, from what size.py counted."""
    import size
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or "none"
    found = list(HOME.glob(f"projects/*/{sid}.jsonl"))
    return size.now(sid, found[0] if found else "") if found or size.counted(sid) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", type=float)
    p.add_argument("--steps")
    p.add_argument("--used", type=float)
    p.add_argument("--week", type=float)
    p.add_argument("--factor", type=float, default=1)
    p.add_argument("--read", type=float, default=15)
    p.add_argument("--either", type=float, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--both", type=float, default=0)
    p.add_argument("--size", type=float)
    a = p.parse_args()
    names = [n for n in (a.steps or "").replace(",", " ").split()]
    if names:
        if a.used is None or not 0 <= a.used <= 100 or a.factor <= 0 or a.read < 0:
            p.error("--steps needs --used between 0 and 100, and a factor above 0")
    elif a.work is None or a.work <= 0 or min(a.read, a.either) < 0 or a.parts < 1 or not 0 <= a.both <= a.work:
        p.error("work must be above 0, read and either 0 or more, parts 1 or more, and both between 0 and work")
    size = a.size * 1e3 if a.size else this_chat()
    if not size:
        p.error("this chat's size was not found: read it with the app's usage tool and give it with --size")
    if names:
        forecast(size, names, a)
        return

    costs = ways(size, a.work, a.read * 1e3, a.parts, a.both, a.either * 1e3)
    stay, one, best = costs["stay"], costs["one new chat"], min(costs, key=costs.get)
    print(f"This chat: {size / 1e3:.0f}k tokens. Work left: {a.work:g} messages.")
    for name, c in costs.items():
        points = c * DOLLARS / POINT
        print(f"  {name:22s} {c / stay - 1:+5.0%}   about {points:.0f}% of a 5-hour limit, {points * WEEK:.1f}% of the week")
    if costs[best] < stay * (1 - TIE):
        print(f"OPEN: {best}")
    else:
        print("SAME COST: staying or one new chat" if one <= stay * (1 + TIE) else "STAY")


if __name__ == "__main__":
    main()
