#!/usr/bin/env python3
"""Is it cheaper to stay in this chat, to open one new chat, or to split the work over several?

--work   messages of work left in total; count a long job as one message for every 9 steps
--read   thousands of tokens this chat already holds and each new chat would have to read again
--either thousands of tokens that must be read whichever way is chosen (default 0)
--parts  how many parts could run side by side in their own chats (default 1)
--both   how many of the messages touch every part, such as notes on a whole cut (default 0)
--size   size of this chat in thousands of tokens; found by itself when left out

Prices, sizes and the model of a chat come from references/numbers-and-sources.md.
"""
import argparse
import os
import sys
from pathlib import Path

REREAD, WRITE, ANSWER = .05, 1, 5              # against one new token of input: GPT-6.3 Astra, 10, 200 and 1,000 credits per million
SHARED, FRESH = 11e3, 7e3                      # measured in three real Codex chats here: the start of a new chat: already cached, new
LIMIT, AFTER, NEW_AFTER = 245e3, 45e3, 34e3    # not measured in Codex yet: where the app summarizes, size after it, new tokens in it
STEPS, GROWTH, SAID = 9, 4e3, 1e3              # steps per message; new and written tokens per step
CREDITS = 200e-6                               # per unit
TIE = .05                                      # a smaller difference is inside the error of this estimate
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


def this_chat():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
    sys.dont_write_bytecode = True
    import host  # noqa: F401  where Codex keeps the record of the chats
    import user_prompt
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    found = list(home.glob(f"projects/*/{os.environ.get('CLAUDE_CODE_SESSION_ID') or 'none'}.jsonl"))
    return user_prompt.scan_transcript(found[0], "")[0][3] if found else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", type=float, required=True)
    p.add_argument("--read", type=float, required=True)
    p.add_argument("--either", type=float, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--both", type=float, default=0)
    p.add_argument("--size", type=float)
    a = p.parse_args()
    if a.work <= 0 or min(a.read, a.either) < 0 or a.parts < 1 or not 0 <= a.both <= a.work:
        p.error("work must be above 0, read and either 0 or more, parts 1 or more, and both between 0 and work")
    size = a.size * 1e3 if a.size else this_chat()
    if not size:
        p.error("this chat's size was not found: read it with the app's usage tool and give it with --size")

    costs = ways(size, a.work, a.read * 1e3, a.parts, a.both, a.either * 1e3)
    stay, one, best = costs["stay"], costs["one new chat"], min(costs, key=costs.get)
    print(f"This chat: {size / 1e3:.0f}k tokens. Work left: {a.work:g} messages.")
    for name, c in costs.items():
        print(f"  {name:22s} {c / stay - 1:+5.0%}   about {c * CREDITS:.0f} credits with GPT-6.3 Astra")
    if costs[best] < stay * (1 - TIE):
        print(f"OPEN: {best}")
    else:
        print("SAME COST: staying or one new chat" if one <= stay * (1 + TIE) else "STAY")


if __name__ == "__main__":
    main()
