"""Turn the plan's usage meter into a number of agents. Read-only, standard library only.

budget.py --used 70 --resets 2026-12-24T10:20:00Z [--share generous | --cap 20]
          [--minutes 60] [--plan "sol:medium*2, luna:small*3"]
budget.py --since 2026-12-24T09:00:00Z     what this chat and its helpers really cost since then

--used/--resets  the 5-hour window, from the usage tool or /usage
--share          little | normal | generous | max | all: part of what is left (default normal)
--cap            a hard cap in points of the 5-hour limit, instead of --share
--plan           model[@effort]:size*count, sizes small, medium, long
"""
import argparse, collections, datetime as dt, json, math, os, re, statistics as st, sys

# USD per million tokens: input, 5-min cache write, 1-hour cache write, cache read, output.
# platform.claude.com/docs/en/about-claude/pricing, read 2026-12-24.
PRICE = {"opus": (4, 5, 8, .2, 20), "sonnet": (2, 2.5, 4, .1, 10), "fable": (8, 10, 16, .2, 40)}
HAIKU, HAIKU_BIG = (.1, .125, .2, .01, .5), (.5, .625, 1, .05, 2.5)  # over 100k-token prompts
# cache write, cache read, output, minutes, largest prompt. "small" is measured on this PC;
# the others are estimates until history replaces them.
SIZE = {"small": (80e3, 400e3, 6e3, 4, 90e3), "medium": (150e3, 2.7e6, 21e3, 12, 140e3),
        "long": (320e3, 17e6, 80e3, 40, 300e3)}
EFFORT = {"low": .5, "medium": 1, "high": 1.5, "xhigh": 3.5, "max": 5}  # rough, from Opus 5.5
SHARE = {"little": .10, "normal": .25, "generous": .60, "max": .85, "all": 1}
FALLBACK = .70  # USD of list price per point, cleanest Pro readings, December 2026


def price(model, prompt):
    if "haiku" in model:
        return HAIKU if prompt <= 100_000 else HAIKU_BIG
    return next((p for k, p in PRICE.items() if k in model), None)


def cost(model, u):
    i, r, w, o = (u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                          "cache_creation_input_tokens", "output_tokens"))
    p = price(model, i + r + w)
    if not p:
        return 0
    h = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
    return (i * p[0] + (w - h) * p[1] + h * p[2] + r * p[3] + o * p[4]) / 1e6


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def this_chat():
    return os.environ.get("CLAUDE_CODE_SESSION_ID") or "none"


def history(days=14, chats=None):
    """Turns (time, cost, file), meter readings and helper transcripts. Fills chats, when given,
    with each main chat's calls: id -> (prompt size, cost, model)."""
    root = os.path.abspath(os.path.expanduser("~/.claude/projects"))
    if os.name == "nt":
        root = "\\\\?\\" + root  # agent transcripts sit deeper than 260 characters
    cut = dt.datetime.now().timestamp() - days * 86400
    rows, meters, agents = {}, set(), collections.defaultdict(dict)
    for d, _, names in os.walk(root):
        for n in names:
            f = os.path.join(d, n)
            if not n.endswith(".jsonl") or os.path.getmtime(f) < cut:
                continue
            for line in open(f, encoding="utf8", errors="ignore"):
                try:
                    j = json.loads(line)
                    m, t = j.get("message") or {}, when(j["timestamp"])
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                if j.get("type") == "assistant" and m.get("usage"):
                    u, model = m["usage"], m.get("model") or ""
                    spent = cost(model, u)
                    rows[m.get("id")] = (t, spent, f)
                    size = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                       "cache_creation_input_tokens"))
                    if os.sep + "subagents" + os.sep in f:
                        agents[f][m.get("id")] = (t, model, spent)
                    elif chats is not None and size:
                        chats.setdefault(f, {})[m.get("id")] = (size, spent, model)
                if "percentUsed" in line and isinstance(m.get("content"), list):
                    for c in m["content"]:
                        if not isinstance(c, dict) or c.get("type") != "tool_result":
                            continue
                        x = c.get("content")
                        x = x if isinstance(x, str) else "".join(
                            y.get("text", "") for y in x or [] if isinstance(y, dict))
                        try:
                            w = json.loads(x)["plan"]["windows"][0]
                            if w["label"].startswith("5") and w["resetsAt"]:
                                meters.add((t, w["percentUsed"], when(w["resetsAt"])))
                        except (ValueError, KeyError, TypeError, IndexError):
                            pass
    return list(rows.values()), meters, agents


def point_value(rows, meters):
    """USD of list price that one point has bought, and every reading behind it. Use elsewhere
    (another device, claude.ai) moves the meter but is not on this PC, so it can only make a point
    look too cheap: the highest reading is the cleanest one. Replayed on 8 past windows it was off
    by 6%, against 38% for adding up the changes between readings."""
    per = [sum(r[1] for r in rows if e - dt.timedelta(hours=5) <= r[0] <= at) / pc
           for at, pc, e in meters if pc >= 5]
    return max(per, default=0) or FALLBACK, per


def rank(values, share):
    """The value that this share of the values stay at or under."""
    v = sorted(values)
    return v[max(0, math.ceil(share * len(v)) - 1)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    a.add_argument("--used", type=float)
    a.add_argument("--resets")
    a.add_argument("--since")
    a.add_argument("--share", choices=SHARE, default="normal")
    a.add_argument("--cap", type=float)
    a.add_argument("--minutes", type=float)
    a.add_argument("--plan")
    args, a = a, a.parse_args()
    if not a.since and (a.used is None or not a.resets):
        args.error("give --used and --resets, or --since")
    now = dt.datetime.now(dt.timezone.utc)
    rows, meters, agents = history()
    if a.since:
        point = point_value(rows, meters)[0]
        mine = [r for r in rows if this_chat() in r[2] and r[0] >= when(a.since)]
        helpers = sum(r[1] for r in mine if os.sep + "subagents" + os.sep in r[2])
        total = sum(r[1] for r in mine)
        print(f"This chat since {a.since}: {total / point:.1f} points, {helpers / point:.1f} of them helpers, "
              f"{len(mine)} steps. Other chats are not counted."
              if mine else "No steps of this chat found since then.")
        return 0
    reset, left = when(a.resets), 100 - a.used
    meters.add((now, a.used, reset))
    point, per = point_value(rows, meters)
    print(f"Left: {left:.0f} points of the 5-hour limit, reset in "
          f"{max(0, (reset - now).total_seconds() / 60):.0f} min")
    print(f"One point is about {point:.0f} credits ({len(per)} readings on this PC, "
          f"range {min(per, default=0):.0f} to {max(per, default=0):.0f})")

    seen = collections.defaultdict(list)
    for r in agents.values():
        v = list(r.values())
        size = "small" if len(v) <= 10 else "medium" if len(v) <= 50 else "long"
        fam = next((k for k in ("haiku", *PRICE) if k in v[0][1]), None)
        if fam:
            mins = (max(x[0] for x in v) - min(x[0] for x in v)).total_seconds() / 60
            seen[fam, size].append((sum(x[2] for x in v), mins))

    def agent(model, size):
        """Likely points, safe points (8 in 10 runs stay under), minutes, runs measured."""
        s = seen[model, size]
        if len(s) >= 3:
            c = [x[0] / point for x in s]
            return st.median(c), rank(c, .8), max(SIZE[size][3], st.median(x[1] for x in s)), len(s)
        w, r, o, mins, big = SIZE[size]
        p = price(model, big)
        c = (w * p[1] + r * p[3] + o * p[4]) / 1e6 / point
        return c, c * 1.5, mins, 0

    print("\nPoints per agent at medium effort, likely/safe (m = measured here, e = estimate)")
    for model in PRICE:
        print(f"  {model:7}" + "".join(
            f"{s} {c:5.2f}/{hi:5.2f}{'m' if n else 'e'}  " for s in SIZE for c, hi, _, n in [agent(model, s)]))

    half_hour = now - dt.timedelta(minutes=30)
    others = sum(r[1] for r in rows if r[0] >= half_hour and this_chat() not in r[2]) / point
    if others >= 1:
        print(f"\nOther chats on this PC used {others:.0f} points in the last 30 minutes. "
              f"They share this window, so leave them room if they are still working.")

    cap = min(a.cap if a.cap is not None else left * SHARE[a.share], max(0, left - 5))
    agents_cap = cap * .75
    print(f"\nCap: {cap:.1f} points. For agents: {agents_cap:.1f}. "
          f"Held back for joining, checking and one retry: {cap - agents_cap:.1f}")
    if not a.plan:
        return 0
    total, safe, slowest = 0, 0, 0
    for part in filter(None, re.split(r"[,\s]+", a.plan)):
        g = re.fullmatch(r"(astra|sol|terra|luna)(?:@(\w+))?:(small|medium|long)(?:\*(\d+))?", part)
        if not g or (g[2] and g[2] not in EFFORT):
            sys.exit(f"Cannot read '{part}'. Use model[@effort]:size*count, e.g. sol@high:medium*3")
        c, hi, mins, _ = agent(g[1], g[3])
        k = EFFORT[g[2] or "medium"]
        total += c * k * int(g[4] or 1)
        safe += hi * k * int(g[4] or 1)
        slowest = max(slowest, mins * k)
    ok = total <= agents_cap and safe <= cap
    print(f"Plan: likely {total:.1f} points, safe {safe:.1f}, slowest agent about {slowest:.0f} min if all run together")
    if a.minutes and slowest > a.minutes * .75:
        ok = False
        print(f"TOO SLOW for {a.minutes:.0f} min: cut the slowest piece smaller or lower its effort")
    if total > agents_cap or safe > cap:
        print("OVER BUDGET: drop the least useful piece, or move a checkable one to a cheaper model")
    print("FITS" if ok else "DOES NOT FIT")
    return 0 if ok else 1


# Codex's records, models and prices in place of Claude's: meter.py beside this file.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import meter  # noqa: E402
globals().update(history=meter.history, price=meter.price, PRICE=meter.PRICE, point_value=meter.point_value, this_chat=meter.this_chat)

if __name__ == "__main__":
    sys.exit(main())
