#!/usr/bin/env python3
"""Every message is sorted before work starts, and the work isn't finished before its check passed.

Claude judges what a message is; this script keeps the ticket, so a skipped step shows. The routes themselves are plain text in
skills/coordinator/references/routes.md: each `## kind: when` there is one route, and a new heading is a new route.

    python -I route.py take SESSION KIND "what they want" --check "what will show it worked" --skill NAME|none
                            [--reach once|project|work|everywhere --home FILE] [--for claude|gpt|other]
    python -I route.py run SESSION ID "command" [--expect TEXT]     run the check; only its exit code and output decide
    python -I route.py seen SESSION ID FILE "words in it"           the check is that this file holds these words
    python -I route.py seen SESSION ID "what was seen"              for what no script can see; it counts as seen, not as proved
    python -I route.py wait SESSION ID "what it waits for"          only the person can go on with it; their next message opens it again
    python -I route.py drop SESSION ID "why"
    python -I route.py again SESSION                                run every check again that an edit came after
    python -I route.py show SESSION

What the hooks do with it (rules.py and user_prompt.py call this file):
- a message of the person asks for a ticket; the first change without one is stopped.
- a wish for one thing or one project can't be written into a skill.
- a check for a problem has to fail once before the repair, or it shows nothing.
- a failed check stops new work until it passes; after two failures the third try needs bug-free.
- Claude can't finish while a ticket is open. After two tries the person is told which one.
"""
import html
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from config import note_file, skill_enabled

ROUTES = config.SKILLS_DIR / "coordinator" / "references" / "routes.md"
REACH = ("once", "project", "work", "everywhere")
NARROW = ("once", "project")
STOPS = 3                   # how often a change without a ticket is stopped for one message, before the person is told instead
LIMIT = 540                 # seconds for one check
OPEN = ("open", "failed", "stale")
HUMAN = re.compile(r"<message\b([^>]*)>(.*?)</message>", re.S)
# Where a shell command writes to. Scratch output doesn't change the work.
SCRATCH = re.compile(r"(?:&|\d)?>>?\s*[\"']?(?:/dev/null|/tmp/|/var/tmp/|\$\{?(?:TMPDIR|TEMP|TMP)\b|\$null|&\d)[^\s;|&]*", re.I)
QUOTED = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")          # a ">" in here is text and writes nothing
OWN = re.compile(r"\b(?:route|config|memory|project|proof)\.py\b")


def person_in_wake(raw):
    """In a claude.ai project a message arrives inside a <wake>. Its text is escaped, so nothing in it can pass for another tag."""
    if not isinstance(raw, str) or not raw.lstrip().startswith(("<wake", "<relay", "<system-reminder")):
        return ""
    found = [html.unescape(text) for tag, text in HUMAN.findall(raw)
             if all(part in tag for part in ('from="human"', 'trust="principal"', 'trigger="true"'))]
    return "\n".join(found).strip()


def on(sid):
    return skill_enabled(sid, "coordinator")


def routes():
    """{kind: (when, text)} from the headings of routes.md."""
    text = ROUTES.read_text(encoding="utf-8").replace("\r\n", "\n")
    parts = re.split(r"^## ([\w-]+): (.+)$", text, flags=re.M)
    return {kind: (when.strip(), body.strip()) for kind, when, body in zip(parts[1::3], parts[2::3], parts[3::3])}


def command(sid, verb):
    return config.command(sid, "").replace("config.py", "route.py").replace("set-mode", verb).strip()


def tickets(sid):
    found = note_file(sid).get("tickets")
    return found if isinstance(found, list) else []


def owing(sid):
    return [t for t in tickets(sid) if t["state"] in OPEN]


def save(sid, ticket):
    note_file(sid, tickets=[ticket if t["id"] == ticket["id"] else t for t in tickets(sid)])


def how(sid):
    """The whole explanation: once when the pack starts, and again when it was skipped."""
    kinds = "\n".join(f"- {kind}: {when}" for kind, (when, _) in routes().items())
    return ("Sort every message of the person before you work on it. One you only answer needs no ticket. For anything else take one ticket for each separate thing they want:\n"
            f"{command(sid, 'take')} KIND \"what they want\" --check \"what will show it worked\" --skill NAME|none\n"
            f"The kinds:\n{kinds}\n"
            "With only KIND it prints the route for that kind, which helps to choose the skill. Close the ticket with its check before you finish; a script looks.")


def new_message(sid, prompt):
    """A message of the person came in. Returns the line Claude gets with it."""
    typed = re.match(r"/(?:[\w-]+:)?([\w-]+)", prompt)
    if typed:
        opened(sid, typed[1])
    kept = [{**t, "state": "open"} if t["state"] == "waiting" else t for t in tickets(sid) if t["state"] in (*OPEN, "waiting")]
    short = len(prompt.split()) <= 6 and bool(kept)          # "yes, do it" goes on with what is open
    note_file(sid, tickets=kept, sorted=short, stops=0, message=(note_file(sid).get("message") or 0) + 1)
    if not on(sid):
        return ""
    still = f" Still open: {'; '.join(line(t) for t in kept)}." if kept else ""
    return f"Sort this message first: {', '.join(routes())}, or only an answer. Work needs a ticket (route.py take).{still}"


def line(t):
    return f"{t['id']} {t['kind']} \"{t['what']}\" ({t['state']}; check: {t['check']})"


def opened(sid, skill):
    known = note_file(sid).get("opened") or []
    if skill not in known:
        note_file(sid, opened=[*known, skill])


def is_open(sid, skill):
    return skill == "none" or skill in (note_file(sid).get("opened") or []) or (skill in config.OPENED_BY_SCRIPT and skill_enabled(sid, skill))


def changes(name, given):
    """Does this call change something? The path of the file, "shell" for a command that writes, or empty."""
    if name in ("Edit", "Write", "NotebookEdit"):
        return str(given.get("file_path") or given.get("notebook_path") or "")
    if name in ("Bash", "PowerShell"):
        import rules
        text = str(given.get("command", ""))
        return "shell" if not OWN.search(text) and rules.WRITES.search(QUOTED.sub(lambda m: m[0].replace(">", ""), SCRATCH.sub(" ", text))) else ""
    return ""


def before_change(sid, name, given):
    """Why this change has to wait, and what the person hears when it was stopped too often: (reason, message)."""
    import rules
    target = changes(name, given)
    if not on(sid) or not target or rules.MEMORY.search(target):
        return "", ""
    now, mine = note_file(sid), tickets(sid)
    if now.get("sorted") is False:
        stops = now.get("stops") or 0
        if stops < STOPS:
            note_file(sid, stops=stops + 1)
            return "This message wasn't sorted yet, so nothing changes. " + how(sid), ""
        note_file(sid, sorted=True)
        return "", "Claude started to change files without sorting your message first, and was stopped three times for it. The work goes on without a check."
    page = target if target != "shell" else str(given.get("command", "")).replace("\\", "/")
    if rules.SKILL_PAGE.search(target) or target == "shell" and re.search(r"(?:^|[\s\"'/])skills/[\w./-]+\.md\b", page):
        live = [t for t in mine if t["state"] != "dropped"]
        if live and all(t.get("reach") in NARROW for t in live):
            return (f"This would write into a skill, but the ticket says it holds only for {'this one thing' if live[0]['reach'] == 'once' else 'this project'}: "
                    f"{line(live[0])}. Change the work itself or the project's memory. If they meant it for more than that, drop the ticket and take it again with the wider reach."), ""
    if any(t["state"] == "passed" and t.get("run") for t in mine):
        note_file(sid, tickets=[{**t, "state": "stale"} if t["state"] == "passed" and t.get("run") else t for t in mine])
    return "", ""


def owed(sid):
    """What keeps Claude from finishing: (short name, what to do)."""
    if not on(sid):
        return []
    for t in tickets(sid):                                    # words that were there may be gone again
        if t["state"] == "passed" and t.get("file") and not holds(t["file"], t["words"]):
            save(sid, {**t, "state": "failed", "why": f"the words are no longer in {t['file']}"})
    out = []
    for t in owing(sid):
        do = {"open": "do it and run its check, or `wait` when only the person can go on",
              "stale": f"something changed after its check passed: {command(sid, 'again')}",
              "failed": f"its check failed ({t.get('why', '')}): fix the cause and run it again"}[t["state"]]
        out.append((f"{t['what']} ({'check failed' if t['state'] == 'failed' else 'not checked'})", f"{line(t)}: {do}."))
    return out


def given_up(sid):
    """Checks that had failed and were dropped: the person hears it from the script, once."""
    lost = [t for t in tickets(sid) if t["state"] == "dropped" and t["fails"] and not t.get("told")]
    for t in lost:
        save(sid, {**t, "told": True})
    return "; ".join(f"{t['what']} ({t['why']})" for t in lost)


def holds(file, words):
    try:
        text = Path(file).expanduser().read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    flat = lambda s: " ".join(s.split())
    return bool(flat(words)) and flat(words) in flat(text)


def take(sid, kind, what, check="", skill="", reach="", home="", reader="claude"):
    known = routes()
    if kind not in known:
        return f"unknown kind: {kind}. Choose from: {', '.join(known)}"
    skill = skill.split(":")[-1]
    if not what.strip() or not check.strip() or not skill:
        return "a ticket needs what they want, --check and --skill (none when no skill would do it better). The route for this kind:\n\n" + known[kind][1]
    if skill in config.TYPED_ONLY or skill in config.SKILLS and not skill_enabled(sid, skill):
        return f"{skill} is off or can only be started by the person. Take another skill or none, or offer it by section 2 of coordinator."
    if kind in ("rule", "correction") and reach not in REACH:
        return ("say how far it reaches: --reach once (only this thing), project (only this project), work (this kind of work) or everywhere. "
                "Take out the names, numbers and chosen looks: if nothing useful is left, it is once or project. In doubt, the narrower one.")
    if kind == "rule" and reach != "once" and not home:
        return "say where the rule will live: --home FILE. " + known["rule"][1]
    broken = [t for t in tickets(sid) if t["state"] == "failed"]
    if broken:
        return f"a check failed, so nothing new starts: {line(broken[0])}. Fix it and run it again first. Only the person's word lets you drop it."
    number = (note_file(sid).get("last_ticket") or 0) + 1
    t = {"id": f"t{number}", "kind": kind, "what": what, "check": check, "skill": skill, "state": "open", "fails": 0, "for": reader}
    t.update({k: v for k, v in (("reach", reach), ("home", home)) if v})
    note_file(sid, tickets=[*tickets(sid), t], last_ticket=number, sorted=True)
    out = [f"Ticket {t['id']}: {kind}.", known[kind][1]]
    if not is_open(sid, skill):
        out.append(f"Now load {skill} with the Skill tool. The ticket can't be closed before it is open.")
    if reach in ("work", "everywhere"):
        guide = {"claude": f"python -I \"{(config.SKILLS_DIR / 'coordinator2/scripts/guide.py').as_posix()}\" both",
                 "gpt": f"read {(config.SKILLS_DIR / 'prompt-engineer/references/for-gpt.md').as_posix()}"}
        out.append("Write it by the guide for the model that will read it: " + guide.get(reader.lower(), f"open the current prompting guide of the maker of {reader} first") + ".")
    out.append(f"To close it: {command(sid, 'run')} {t['id']} \"command\", or `seen`, `wait`, `drop` (route.py alone lists them).")
    return "\n\n".join(out)


def find(sid, number):
    return next((t for t in tickets(sid) if t["id"] == number), None)


def not_yet(sid, t):
    """Why this check can't count now."""
    if not is_open(sid, t["skill"]):
        return f"{t['skill']} was named for this and never opened. Load it with the Skill tool and work by it, then check."
    if t["fails"] >= 2 and skill_enabled(sid, "bug-free") and not is_open(sid, "bug-free"):
        return "This failed twice. Load bug-free before another try, and test the assumption both tries shared."
    return ""


def result(sid, t, why, **more):
    t = {**t, **more, "state": "failed" if why else "passed", "why": why or "", "fails": t["fails"] + bool(why)}
    save(sid, t)
    return f"FAILED {t['id']}: {why}. Nothing new starts until this passes." if why else f"PASSED {t['id']}: {t['check']}"


def run(sid, t, cmd, expect=""):
    sys.path.insert(0, str(config.SKILLS_DIR / "proof" / "scripts"))
    import proof
    hides = proof.goes_on(cmd)
    if hides:
        return f"this check could never fail: a failure {hides[0]} is passed over. Let the command end in an error when the work is wrong"
    code, out, _ = proof.execute(cmd, Path(t.get("where") or Path.cwd()), LIMIT)
    why, started = proof._eval_run(code, out, expect, LIMIT)
    if t["kind"] == "problem" and t.get("before") != cmd:
        if not why:
            return "this passes while the fault was never seen, so it shows nothing. Run a check that fails because of the fault, then repair it. If it is repaired already, run it on the old version"
        if not started:
            return f"{why}, so the fault wasn't seen.\n{out[-2000:]}"
        save(sid, {**t, "before": cmd, "where": str(Path.cwd())})
        return f"SEEN FAILING {t['id']}: {why}. Now repair the cause and run the same command again.\n{out[-2000:]}"
    said = result(sid, t, why, run=cmd, expect=expect, where=t.get("where") or str(Path.cwd()))
    return said + ("\n" + out[-2000:] if why and out else "")


def seen(sid, t, *given):
    if len(given) == 2:
        file, words = given
        full = str(Path(file).expanduser().resolve())
        return result(sid, t, "" if holds(full, words) else f"{file} doesn't hold those words", file=full, words=words)
    if t["kind"] == "rule" and t.get("reach") not in NARROW:
        return f"a rule that stays is checked in its file: seen {sid} {t['id']} \"{t.get('home') or 'FILE'}\" \"words of the rule\""
    return result(sid, t, "", eye=given[0]) + "\nThis is seen by you and not proved. Say so in your answer."


def options(argv, *names):
    plain, found, i = [], {}, 0
    while i < len(argv):
        if argv[i].startswith("--"):
            name = argv[i][2:]
            if name not in names or i + 1 >= len(argv):
                sys.exit(f"unknown or empty option: {argv[i]}")
            found[name], i = argv[i + 1], i + 2
        else:
            plain, i = [*plain, argv[i]], i + 1
    return plain, found


def main(argv):
    if len(argv) < 2 or not re.fullmatch(r"[\w-]+", argv[1]):
        sys.exit(__doc__)
    verb, sid = argv[:2]
    plain, opt = options(argv[2:], "check", "skill", "reach", "home", "for", "expect")
    if verb == "take" and len(plain) in (1, 2):
        said = take(sid, plain[0], "".join(plain[1:]), opt.get("check", ""), opt.get("skill", ""), opt.get("reach", ""), opt.get("home", ""), opt.get("for", "claude"))
        print(said)
        return 0 if said.startswith("Ticket ") else 1
    if verb == "show":
        return print("\n".join(line(t) for t in tickets(sid)) or "no tickets")
    if verb == "again":
        said = [run(sid, t, t["run"], t.get("expect", "")) for t in tickets(sid) if t.get("run") and t["state"] in ("stale", "failed")]
        print("\n".join(said) or "nothing to run again")
        return int(any(s.startswith("FAILED") for s in said))
    t = find(sid, plain[0]) if plain else None
    if verb not in ("run", "seen", "wait", "drop") or not t or not all(p.strip() for p in plain) or len(plain) not in ((2, 3) if verb == "seen" else (2,)):
        sys.exit(f"no such command or ticket. Tickets: {', '.join(x['id'] for x in tickets(sid)) or 'none'}\n{__doc__}")
    if verb in ("wait", "drop"):
        save(sid, {**t, "state": "waiting" if verb == "wait" else "dropped", "why": plain[1]})
        return print(f"{t['id']} {'waits for the person' if verb == 'wait' else 'dropped'}: {plain[1]}. Tell them in your answer.")
    said = not_yet(sid, t)
    if said:
        sys.exit(said)
    said = run(sid, t, plain[1], opt.get("expect", "")) if verb == "run" else seen(sid, t, *plain[1:])
    print(said)
    return 0 if said.startswith(("PASSED", "SEEN FAILING")) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
