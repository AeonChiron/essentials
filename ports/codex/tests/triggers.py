#!/usr/bin/env python3
"""Does GPT open the right skill by itself, and leave the others closed? The requests are in triggers.json.

    python -I triggers.py                          is the list complete? No Codex, no GPT
    python -I triggers.py --pretend                can this test tell right from wrong? The real Codex with a pretend GPT, free
    python -I triggers.py --live [--each 1] [NAME ...]    the real test. IT USES YOUR GPT ALLOWANCE: one chat for each request

--live needs the pack installed in your own Codex, with its hooks trusted. Each chat may only read, works in an empty throwaway
folder, saves nothing in your projects, and is stopped as soon as the answer is known. "opens" passes when GPT goes to that
skill's page. "stays closed" passes when it doesn't; "goes to" names the skill that is meant instead.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402
from fake_model import Fake  # noqa: E402

LIST = json.loads((HERE / "triggers.json").read_text(encoding="utf-8"))
SKILLS = HERE.parents[2] / "skills" if (HERE.parents[2] / "skills").is_dir() else HERE.parent / "raw/dist/plugins/essentials/skills"
PAGE = re.compile(r"skills[\\/]+([\w-]+)[\\/]+SKILL\.md")
SECONDS = 180


def faults():
    """What would make the list worthless."""
    out, names = [], sorted(p.name for p in SKILLS.iterdir() if p.is_dir())
    if sorted(LIST) != names:
        out.append(f"the list and the pack don't hold the same skills: {sorted(set(LIST) ^ set(names))}")
    said = [s for v in LIST.values() for s in (*v["opens"], *(x["say"] for x in v["stays closed"]))]
    out += [f"twice in the list: {s}" for s in sorted({s for s in said if said.count(s) > 1})]
    for name, v in LIST.items():
        if len(v["opens"]) < 3 or len(v["stays closed"]) < 3:
            out.append(f"{name}: fewer than three requests of a kind")
        if name != "director" and sum(name in s.lower() for s in v["opens"]) > 1:
            out.append(f"{name}: more than one request says its name, so they don't show that it opens by itself")
        out += [f"{name}: goes to an unknown skill, or to itself: {x['goes to']}" for x in v["stays closed"] if "goes to" in x and (x["goes to"] == name or x["goes to"] not in names)]
    return out


def judge(cmd, env, cwd, name, wanted, instead=None):
    """Follow one chat, and stop it as soon as the answer is known. Gives (right or not, the skills it went to)."""
    p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    clock = threading.Timer(SECONDS, p.kill)
    clock.start()
    went, answered, last = [], False, ""
    for line in p.stdout:
        last = line.strip() or last
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get("item") or {}
        if item.get("type") not in (None, "agent_message", "reasoning"):       # what it did, not what it said
            went += [n for n in PAGE.findall(item.get("command") or json.dumps(item)) if n not in went]
        answered = answered or item.get("type") == "agent_message" or event.get("type") == "turn.completed"
        if name in went or instead in went:
            break
    clock.cancel()
    p.kill()
    p.wait()
    if not went and not answered:
        raise RuntimeError(f"GPT never answered: {last[:300]}")
    return (name in went) == wanted, went


def pretend():
    """The test must see both faults: a skill that stays closed when it should open, and one that opens when it shouldn't."""
    pc = R.Pc()
    bad = 0
    for what, goes, wanted, right in (("opens, as it should", "x1", True, True), ("stays closed, but should open", None, True, False),
                                      ("another one opens instead", "proof", True, False), ("stays closed, as it should", None, False, True), ("opens, but shouldn't", "x1", False, False)):
        fake = Fake([*([R.opens(pc, goes)] if goes else []), R.say("I could open skills/x1/SKILL.md, but this is only talk.")])
        got, went = judge([R.CODEX, "exec", *R.pretend(fake.port), "a request"], pc.env, pc.work, "x1", wanted)
        fake.close()
        bad += got != right
        print(f"{'ok  ' if got == right else 'FAIL'} {what}: judged {'right' if got else 'wrong'}, went to {went or 'none'}")
    pc.close()
    return bad


def live(names, each):
    """director only opens when the person types it, which run.py's test "names" shows without GPT. So here it must only stay closed."""
    jobs = [(n, s, True, None) for n in names if n != "director" for s in LIST[n]["opens"][:each]]
    jobs += [(n, x["say"], False, x.get("goes to")) for n in names for x in LIST[n]["stays closed"][:each]]
    print(f"{len(jobs)} chats with your own GPT")

    def one(name, said, wanted, instead):
        with tempfile.TemporaryDirectory(prefix="essentials-triggers-", ignore_cleanup_errors=True) as empty:
            return judge([R.CODEX, "exec", "--json", "--skip-git-repo-check", "--sandbox", "read-only", said], {**os.environ, "PROJECTS_HOME": empty}, empty, name, wanted, instead)

    bad = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for (name, said, wanted, _), (good, went) in zip(jobs, pool.map(lambda j: one(*j), jobs)):
            bad += not good
            print(f"{'ok  ' if good else 'FAIL'} {name} {'opens' if wanted else 'stays closed'} | went to {', '.join(went) or 'none'} | {said}", flush=True)
    print(f"{len(jobs) - bad} of {len(jobs)} as expected")
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    each = int(args.pop(args.index("--each") + 1)) if "--each" in args else None
    names = [a for a in args if not a.startswith("--")] or list(LIST)
    if wrong := faults() + [f"no such skill: {n}" for n in names if n not in LIST]:
        sys.exit("fail:\n  " + "\n  ".join(wrong))
    print(f"ok: {len(LIST)} skills, {sum(len(v['opens']) for v in LIST.values())} requests that should open one, {sum(len(v['stays closed']) for v in LIST.values())} that shouldn't")
    sys.exit(bool((live(names, each) if "--live" in args else 0) + (pretend() if "--pretend" in args else 0)))


if __name__ == "__main__":
    main()
