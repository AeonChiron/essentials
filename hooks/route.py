#!/usr/bin/env python3
"""Every message is sorted before work starts, and the work isn't finished before its check passed.

Claude judges what a message is; this script keeps the ticket, so a skipped step shows. The routes themselves are plain text in
skills/coordinator/references/routes.md: each `## kind: when` there is one route, and a new heading is a new route.

    python -I route.py take SESSION KIND "what they want" --check "what will show it worked" --skill NAME|none --prompt rebuilt|clear
                            [--reach once|project|work|everywhere --for claude|gpt|any --worker SKILL|everyone|none --home FILE]
                            [--work film|website|...|none --examples "what they picked to build on"]
    python -I route.py run SESSION ID "command" [--expect TEXT]     run the check; only its exit code and output decide
    python -I route.py seen SESSION ID FILE "words in it"           the check is that this file holds these words
                            [--always "why"] [--test NAME]          for a lasting rule certify.py looks too: remembered, right place, right model;
                                                                    a rule in a script also names the test that shows it
    python -I route.py seen SESSION ID "what was seen"              for what no script can see; it counts as seen, not as proved
    python -I route.py good SESSION ID "the weakest point" "what was done about it"     small work someone looks at, or cobra is off
    python -I route.py brief SESSION ID                             what cobra needs: the person's words and their taste
    python -I route.py verdict SESSION ID good|repair "why" THING   cobra's judgement; only cobra gives it
    python -I route.py yes SESSION "their exact words"              the person ordered the step that was just stopped; good for that one call, once,
                                                                    or for each merge that the words or the question on their card name, once each
    python -I route.py did SESSION WORKER RULE "what shows it"      a rule on a worker's checklist was kept; `not` with a reason when it has no place here
    python -I route.py learned SESSION WORKER "the lesson" "what showed it"     what a skill should do differently next time, seen by itself
    python -I route.py shown SESSION "the first words of the answer" ["the first words of the rebuilt prompt"]     in a claude.ai project
    python -I route.py handed SESSION "the new chat, or why none is needed"      after the note that this chat got too big
    python -I route.py wait SESSION ID "what it waits for"          only the person can go on with it; their next message opens it again
    python -I route.py drop SESSION ID "why"
    python -I route.py again SESSION                                run every check again that an edit came after
    python -I route.py show SESSION

What the hooks do with it (rules.py and user_prompt.py call this file):
- a message of the person asks for a ticket; the first change without one is stopped.
- a wish for one thing or one project can't be written into a skill.
- a check for a problem has to fail once before the repair, or it shows nothing.
- a failed check stops new work until it passes; after two failures the third try needs bug-free.
- something made for people to look at or read needs cobra's "good", given by a helper that didn't make it, on the thing as it is now.
- a step that can't be undone (undo.py) waits for the person's own words.
- in a claude.ai project no hook sees the answers, so Claude says with `shown` how the answer began, and is stopped until it did.
- the rules on a worker's checklist (workers.py) are answered one by one before Claude finishes.
- Claude can't finish while a ticket is open. After two tries the person is told which one.
"""
import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
import undo
import workers
from config import note_file, one_at_a_time, skill_enabled

ROUTES = config.SKILLS_DIR / "coordinator" / "references" / "routes.md"
REACH = ("once", "project", "work", "everywhere")
NARROW = ("once", "project")
STOPS = 3                   # how often a change without a ticket is stopped for one message, before the person is told instead
SAID = 5                    # messages of the person that are kept, to find their yes in
LIMIT = 540                 # seconds for one check
LOOKS = 3                   # how often cobra looks at one thing; after that the person decides
OPEN = ("open", "failed", "stale")
WHILE_WORKING = "A message arrived in the bound thread"
HUMAN = re.compile(r"<message\b([^>]*)>(.*?)</message>", re.S)
# Where a shell command writes to. Scratch output doesn't change the work.
SCRATCH = re.compile(r"(?:&|\d)?>>?\s*[\"']?(?:/dev/null|/tmp/|/var/tmp/|\$\{?(?:TMPDIR|TEMP|TMP)\b|\$null|&\d)[^\s;|&]*", re.I)
QUOTED = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")          # a ">" in here is text and writes nothing
OWN = re.compile(r"\b(?:route|config|memory|project|proof|workers)\.py\b")


# The whole rule for rebuilding. A script can't see whether words are good enough, so Claude judges and the ticket holds it to that.
REBUILD = ("--prompt rebuilt when an expert's wording of this would get a better result than theirs, the way a supervisor steps in for a student; "
           "then the rebuilt prompt opens your answer. --prompt clear when anyone would understand it and do it well as it stands.")


def person_in_wake(raw):
    """In a claude.ai project a message arrives inside a <wake>. Its text is escaped, so nothing in it can pass for another tag."""
    if not isinstance(raw, str) or not raw.lstrip().startswith(("<wake", "<relay", "<system-reminder", WHILE_WORKING)):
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


@one_at_a_time
def save(sid, ticket):
    note_file(sid, tickets=[ticket if t["id"] == ticket["id"] else t for t in tickets(sid)])


def how(sid):
    """The whole explanation: once when the pack starts, and again when it was skipped."""
    kinds = "\n".join(f"- {kind}: {when}" for kind, (when, _) in routes().items())
    return ("Sort every message of the person before you work on it. One you only answer needs no ticket. For anything else take one ticket for each separate thing they want:\n"
            f"{command(sid, 'take')} KIND \"what they want\" --check \"what will show it worked\" --skill NAME|none{' --prompt rebuilt|clear' if judges(sid) else ''}\n"
            f"{REBUILD + chr(10) if judges(sid) else ''}"
            f"The kinds:\n{kinds}\n"
            "With only KIND it prints the route for that kind, which helps to choose the skill. Close the ticket with its check before you finish; a script looks.")


def judges(sid):
    """Is rebuilding on, so that a ticket says whether these words need it?"""
    return skill_enabled(sid, "prompt-engineer") and not note_file(sid).get("no_rebuild")


@one_at_a_time
def new_message(sid, prompt, project=False):
    """A message of the person came in. Returns the line Claude gets with it. project: it came in a claude.ai project, where only
    a tool call reaches the person and no record is kept."""
    import user_prompt as up
    before = note_file(sid)
    prompt = config.hide(prompt)
    said = [*(before.get("said") or []), prompt[:6000]][-SAID:]
    off = bool(up.STOP.search(up.own_words(prompt)) or before.get("no_rebuild") and not up.TYPED.match(prompt))
    rebuild = [] if off else before.get("promised") or []           # only what a ticket promised; 1.8 counted every long message, under another name
    if project:
        note_file(sid, project=True)
    asked = (before.get("no_return") or {}).get("call") or ""        # the step that was stopped last: a plain yes now answers that one
    note_file(sid, said=said, yes="", no_return={}, asked_call=asked, no_rebuild=off, promised=rebuild, unshown=0)
    typed = re.match(r"/(?:[\w-]+:)?([\w-]+)", prompt)
    rules_of = ""
    if typed:
        opened(sid, typed[1])
        if skill_enabled(sid, typed[1]) and typed[1] not in workers.APART:
            rules_of = workers.opened(sid, typed[1])
    kept = [{**t, "state": "open"} if t["state"] == "waiting" else t for t in tickets(sid) if t["state"] in (*OPEN, "waiting")]
    short = len(prompt.split()) <= 6 and bool(kept)          # "yes, do it" goes on with what is open
    note_file(sid, tickets=kept, sorted=short, stops=0, message=(note_file(sid).get("message") or 0) + 1)
    first = ""
    if project and unseen(sid):
        first = f" Together with your answer, run {command(sid, 'shown')} \"its first words\"."
    if not on(sid):
        return first.strip()
    still = f" Still open: {'; '.join(line(t) for t in kept)}." if kept else ""
    return f"Sort this message first: {', '.join(routes())}, or only an answer. Work needs a ticket (route.py take).{still}{first}" + (f"\n{rules_of}" if rules_of else "")


def unseen(sid):
    """In a project: what the answer has to begin with, until Claude said that it did. No hook sees what is posted there."""
    now, need = note_file(sid), []
    if not now.get("greeted"):
        need.append(f'the line "{config.settings_line(sid)}"')
    if now.get("promised") and skill_enabled(sid, "prompt-engineer"):
        need.append("the rebuilt prompt in a code block (" + "; ".join(f'"{m}..."' for m in now["promised"]) + ")")
    if not need:
        return []
    return [("opening of the answer", f"the answer has to open with {', then '.join(need)}. If it did, don't post it again, only run: "
             f"{command(sid, 'shown')} \"its first words\" \"first words of the rebuilt prompt\". If it didn't, edit that answer so that it does, then run it.")]


@one_at_a_time
def shown(sid, *opening):
    now, said = note_file(sid), [config.plain(o) for o in opening]
    if not now.get("greeted"):
        line = config.plain(config.settings_line(sid))
        if not any(len(s.split()) >= 5 and (line.startswith(s) or s.startswith(line)) for s in said):
            return f'the first answer has to open with: "{config.settings_line(sid)}"'
        said = said[1:]
    if now.get("promised") and skill_enabled(sid, "prompt-engineer") and not any(len(s.split()) >= 4 for s in said):
        return "give the first words of the rebuilt prompt too"
    config.greeted(sid)
    note_file(sid, promised=[], unshown=0)
    return ""


@one_at_a_time
def before_answer(sid, name, given):
    """In a project, where the app runs hooks for posts: the answer holds the rebuilt prompt that a ticket promised. Returns (reason, message) like before_change."""
    import user_prompt as up
    missing, text = note_file(sid).get("promised") or [], str(given.get("text", ""))
    if name.endswith("hearthbot__post_message") and not note_file(sid).get("greeted"):
        if config.plain(config.settings_line(sid)) not in config.plain(text):
            return f'The first answer in a chat opens with this line, word for word: "{config.settings_line(sid)}"', ""
        config.greeted(sid)
    if not name.endswith("hearthbot__post_message") or not missing or not skill_enabled(sid, "prompt-engineer"):
        return "", ""
    if given.get("update_type") == "progress" and len(text) <= 250:     # a word in passing
        return "", ""
    if up.prompts_in(text):
        note_file(sid, promised=[], unshown=0)
        return "", ""
    times = note_file(sid).get("unshown") or 0
    if times < 2:
        note_file(sid, unshown=times + 1)
        return ("no rebuilt prompt in this answer, though a ticket promised one: " + "; ".join(f'"{m}..."' for m in missing) +
                ". Open the answer with it in a code block, by the prompt-engineer skill, and send it again."), ""
    note_file(sid, promised=[], unshown=0)
    return "", "Claude was sent back twice and still answered without the rebuilt prompt."


@one_at_a_time
def before_no_return(sid, name, given):
    """A step that can't be undone needs the person's own order for this very call. The order is used up when the call goes through."""
    kind = undo.cannot(name, given)
    if not kind:
        return ""
    does = {"command": given.get("command")} if name in ("Bash", "PowerShell") else {} if kind == undo.DIRECTOR else given     # not how Claude describes it
    call = hashlib.sha256(json.dumps([kind if kind == undo.DIRECTOR else name, does], sort_keys=True, default=str).encode()).hexdigest()[:16]
    if note_file(sid).get("yes") == call:
        note_file(sid, yes="", no_return={})
        return ""
    groups = undo.named(kind, name, given)
    note_file(sid, no_return={"kind": kind, "call": call, "names": [sorted(g)[:40] for g in groups or []], "pulls": undo.pulls(given) if kind == "merge" else []})
    if kind == undo.DIRECTOR:
        return (f"The person decides about a long run ({kind}). If they asked for one or just said yes to it, name their words and load it again: {command(sid, 'yes')} \"their exact words\". "
                "Otherwise offer it now, in one line of your answer: what it would finish while they are away, and what it would still ask them. A plain yes in their next message starts it.")
    return (f"This can't be undone ({kind}). If the person ordered exactly this, name their words, and then run the same call again: {command(sid, 'yes')} \"their exact words\". "
            "The words must order this step and name what it is done to: everyone who gets it, every folder that goes. They open this one call, once. "
            "Otherwise prepare everything up to this step, show exactly what will happen, and ask them. A plain yes in their next message then opens this same call, and no other.")


@one_at_a_time
def before_verdict(sid, name, given, helper):
    """The maker doesn't approve the work. A helper's verdict counts; the main chat is stopped twice, for places where no helper can run."""
    if name not in ("Bash", "PowerShell") or not re.search(r"route\.py[\"']?\s+verdict\b", str(given.get("command", ""))):
        return ""
    if helper:
        note_file(sid, judge="helper")
        return ""
    times = note_file(sid).get("own_verdict") or 0
    note_file(sid, own_verdict=times + 1, judge="self")
    return "" if times >= 2 else "Whoever made it doesn't approve it. Load cobra with the Skill tool, with the session, the ticket and the path; it looks with fresh eyes and records its own verdict."


def print_of(thing):
    """A fingerprint of a file or folder, so that a verdict holds only for what was looked at. Empty for a web address."""
    path = Path(thing).expanduser()
    try:
        files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        return hashlib.sha256("".join(f"{p.name}{hashlib.sha256(p.read_bytes()).hexdigest()}" for p in files).encode()).hexdigest()[:16]
    except OSError:
        return ""


def needs_cobra(sid, t):
    return bool(t.get("work")) and t["kind"] == "make" and skill_enabled(sid, "cobra")


def brief(sid, t):
    before = f"\n\nYour last findings, look {t['looks']}:\n{t['verdict']['why']}" if t.get("verdict") else ""
    return f"The person wrote:\n{t.get('asked', '')}\n\nWhat this ticket is for: {t['what']}\n\nWhat the maker says it builds on: {t.get('examples') or 'nothing named'}\n\n{taste().for_work(t.get('work') or 'other')}{before}\n\n{workers.opened(sid, 'cobra')}".rstrip()


@one_at_a_time
def verdict(sid, t, says, why, thing):
    looks = (t.get("looks") or 0) + 1
    if says not in ("good", "repair"):
        return "the verdict is good or repair"
    if looks > LOOKS:
        return f"cobra looked {LOOKS} times. The person decides now: use wait, and show them the thing and what is left"
    path = Path(thing).expanduser()
    if "://" not in thing and not path.exists():
        return f"{thing} isn't there, so it can't have been looked at"
    own = note_file(sid).get("judge") == "self"
    save(sid, {**t, "looks": looks, "verdict": {"says": says, "why": why, "thing": thing if "://" in thing else str(path.resolve()), "print": print_of(thing), "own": own}})
    note_file(sid, judge="", own_verdict=0)
    return ""


@one_at_a_time
def yes(sid, words):
    flat = lambda s: " ".join(re.sub(r"[^\w ]", " ", s.lower()).split())
    now, given = note_file(sid), flat(words)
    step, said, used = now.get("no_return") or {}, now.get("said") or [], now.get("used") or []
    if not step:
        return "no step is waiting for a yes"
    kind, found, spent = step["kind"], False, ""
    taps = [undo.TAP.fullmatch(message) for message in said]          # of a press on a button only its own words count
    cut = [re.split(r"(?<=[.!?])\s+|\n+", tap[1] if tap else message) for tap, message in zip(taps, said)]
    for i, message in enumerate(said):
        for j, sentence in enumerate(cut[i]):
            if not given or f" {given} " not in f" {flat(sentence)} ":
                continue
            found = True
            plan = undo.meant(sentence, taps[i]) if kind == "merge" else {}         # the merges they said yes to, when they were named
            agreed = undo.agrees(kind, sentence, " ".join(filter(None, taps[i].groups()[1:])) if taps[i] else "") and (
                bool(plan and taps[i]) or i == len(said) - 1 and now.get("asked_call") == step["call"])
            if not agreed and not undo.orders(kind, words, sentence, [set(g) for g in step.get("names") or []]):
                continue
            if undo.taken_back([*cut[i][j + 1:], *(s for later in cut[i + 1:] for s in later)]):
                continue
            order = hashlib.sha256(f"{kind}|{message}|{sentence}".encode()).hexdigest()[:16]
            these = step.get("pulls") or [step["call"]]
            if plan and all(plan.values()) and not set(these) <= set(plan.values()):
                continue                    # a pull request they didn't name
            before = [u for u in used if u.split(":")[0] == order]
            uses = [f"{order}:{one}" for one in these] if plan else [order]
            if before and (not plan or order in before) or set(uses) & set(before) or plan and len(before) + len(uses) > len(plan):
                spent = (f"that yes covers {len(plan)} merges ({', '.join(plan)}), each one once, and this isn't one that is left. Ask them" if len(plan) > 1 else
                         "that order was used already, for one call. Put what is left into one call and ask them, or show them what comes next")
                continue                    # a later message can hold the same words
            note_file(sid, yes=step["call"], used=[*used, *uses][-40:])
            return ""
    return spent or (f"those words don't order this step ({kind}), don't name what it is done to, or were taken back later. Show them exactly what will happen and ask; a plain yes then opens this call" if found else "the person didn't write those words, in one sentence, in their last messages. Ask them")


def line(t):
    return f"{t['id']} {t['kind']} \"{t['what']}\" ({t['state']}; check: {t['check']})"


@one_at_a_time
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


@one_at_a_time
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


@one_at_a_time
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
    if not any(t["state"] == "waiting" for t in tickets(sid)):
        out += [(f"rule {i} of {w}", f"{i} on the checklist of {w}: \"{rule}\". Do it, then {command(sid, 'did')} {w} {i} \"what shows it\", or `not` with the reason it has no place here.")
                for w, i, rule in workers.left(sid)]
    due = note_file(sid).get("handoff")
    if due and skill_enabled(sid, "handoff"):
        out.append(("handoff", f"this chat is at {due}. Hand off what is left with the handoff skill, or say why nothing has to move: {command(sid, 'handed')} \"the new chat, or why none is needed\"."))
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


def taste():
    sys.path.insert(0, str(config.SKILLS_DIR / "memory-engine" / "scripts"))
    import taste as page
    return page


@one_at_a_time
def take(sid, kind, what, check="", skill="", reach="", home="", reader="", work="", worker="", prompt="", examples=""):
    known = routes()
    if kind not in known:
        return f"unknown kind: {kind}. Choose from: {', '.join(known)}"
    skill = skill.split(":")[-1]
    if judges(sid) and what.strip() and prompt not in ("rebuilt", "clear"):
        return "say whether their words need an expert's: " + REBUILD
    if not what.strip() or not check.strip() or not skill:
        return "a ticket needs what they want, --check and --skill (none when no skill would do it better). The route for this kind:\n\n" + known[kind][1]
    if skill in config.SKILLS and not skill_enabled(sid, skill):
        return f"{skill} is off. Take another skill or none, or offer it by section 2 of coordinator."
    what, check = config.hide(what), config.hide(check)
    if kind in ("rule", "correction") and reach not in REACH:
        return ("say how far it reaches: --reach once (only this thing), project (only this project), work (this kind of work) or everywhere. "
                "Take out the names, numbers and chosen looks: if nothing useful is left, it is once or project. In doubt, the narrower one.")
    reader, worker = reader.lower(), worker.split(":")[-1].lower()
    lasting = kind in ("rule", "correction") and reach in ("work", "everywhere") or kind == "rule" and reach == "project"
    if lasting and not reader:
        return "say which model it is for: --for claude, --for gpt or --for any. Only `any` when they meant every model; don't generalize what was said about one."
    if kind == "rule" and lasting and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", worker):
        return "say who has to do it: --worker SKILL (its checklist gets the rule), everyone, or none for a taste or a fact, which nobody carries out."
    if kind == "rule" and lasting and worker != "none":
        home = home or workers.file(worker).as_posix()
    if kind == "rule" and reach != "once" and not home:
        return "say where the rule will live: --home FILE. " + known["rule"][1]
    if kind == "make" and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", work):
        return f"say what kind of work a person will look at or read: --work film, website, letter... or none. Pages about their taste: {', '.join(taste().kinds()) or 'none yet'}"
    if kind == "make" and work != "none" and not examples.strip():
        return ("say what it builds on: --examples \"the ones they picked\", or what is already theirs, such as their look, their voice or the piece you change. "
                "Taste decides nothing here, as in a plan or a report? Say so there in a few words. "
                "Nothing yet? Then don't make it. Take a `find` ticket, show them real examples from online, not drafts of your own, and let them pick; the `make` route says how.")
    broken = [t for t in tickets(sid) if t["state"] == "failed"]
    if broken:
        note_file(sid, sorted=True)         # the repair is the work now, so the message doesn't hold it up
        return f"a check failed, so nothing new starts: {line(broken[0])}. Fix it and run it again first. Only the person's word lets you drop it."
    number = (note_file(sid).get("last_ticket") or 0) + 1
    t = {"id": f"t{number}", "kind": kind, "what": what, "check": check, "skill": skill, "state": "open", "fails": 0, "for": reader or "claude", "asked": ((note_file(sid).get("said") or [""])[-1])}
    t.update({k: v for k, v in (("reach", reach), ("home", home), ("work", "" if work == "none" else work), ("examples", config.hide(examples.strip()))) if v})
    note_file(sid, tickets=[*tickets(sid), t], last_ticket=number, sorted=True)
    out = [f"Ticket {t['id']}: {kind}.", known[kind][1]]
    if judges(sid) and prompt == "rebuilt":
        note_file(sid, promised=[*(note_file(sid).get("promised") or []), " ".join(what.split()[:7])])
        out.append("Your answer opens with the rebuilt prompt in a code block, by the prompt-engineer skill." +
                   (f" Together with that answer, run {command(sid, 'shown')} \"its first words\" \"first words of the rebuilt prompt\"." if note_file(sid).get("project") else ""))
    if kind in ("make", "problem", "continue") and skill_enabled(sid, "director") and not note_file(sid).get("offered") and not is_open(sid, "director"):
        note_file(sid, offered=True)
        out.append("Could this go on for many steps without their eyes? Then offer director: load it, which a script stops until they said yes, and put the offer in one line of your answer: what it would finish while they are away, and what it would still ask them. "
                   "On their yes, load it again. Don't offer it for a short job, and start on the work meanwhile.")
    if not is_open(sid, skill):
        out.append(f"Now load {skill} with the Skill tool. The ticket can't be closed before it is open.")
    if needs_cobra(sid, t):
        out.append(f"{taste().for_work(work)}\nWhen it is finished, load cobra with the Skill tool: \"{sid} {t['id']} PATH\". It has to say that this is good before the ticket closes.")
    elif t.get("work"):
        out.append(f"{taste().for_work(work)}\nBefore you show it, hold it against those lines and against the best of its kind you know, find the weakest point and repair it. "
                   f"It can't be closed without: {command(sid, 'good')} {t['id']} \"the weakest point\" \"what was done about it\"")
    if kind == "rule" and lasting and worker != "none" and Path(home) == workers.file(worker):
        out.append(f"Put it on the checklist of {worker}, which {worker} has to answer rule by rule each time it works:\n"
                   f"{command('', '').replace('route.py', 'workers.py').strip()} add {worker} {reader} \"the rule in one line\" --said \"their exact words\"\n"
                   f"Then close it: {command(sid, 'seen')} {t['id']} \"{home}\" \"words of the rule\"")
    if reach in ("work", "everywhere"):
        both = f"{config.python()} -I \"{(config.SKILLS_DIR / 'coordinator2/scripts/guide.py').as_posix()}\" both"
        guide = {"claude": both, "gpt": both[:-4] + "gpt", "any": both[:-4] + "all, so that it fits both"}
        out.append("Write it by the guide for the model that will read it: " + guide.get(reader.lower(), f"open the current prompting guide of the maker of {reader} first") + ".")
    out.append(f"To close it: {command(sid, 'run')} {t['id']} \"command\", or `seen`, `wait`, `drop` (route.py alone lists them).")
    return "\n\n".join(out)


def find(sid, number):
    return next((t for t in tickets(sid) if t["id"] == number), None)


def not_yet(sid, t):
    """Why this check can't count now."""
    if not is_open(sid, t["skill"]):
        return f"{t['skill']} was named for this and never opened. Load it with the Skill tool and work by it, then check."
    if lasts(t) and skill_enabled(sid, "prompt-engineer") and not is_open(sid, "prompt-engineer"):
        return "a rule that stays is worded by prompt-engineer's page. Load it with the Skill tool, hold the wording against it, then check"
    if needs_cobra(sid, t):
        v = t.get("verdict") or {}
        if v.get("says") == "repair" and (t.get("looks") or 0) >= LOOKS:
            return f"cobra looked {LOOKS} times and still isn't satisfied: {v['why']}. Use wait: show the person the thing, what cobra says and what you would do"
        if v.get("says") != "good":
            return (f"cobra sent it back: {v['why']}. Repair that, then let cobra look again" if v else "cobra hasn't looked yet") + f": load it with \"{sid} {t['id']} PATH\""
        if v["print"] and v["print"] != print_of(v["thing"]):
            return f"it changed after cobra called it good. Let cobra look once more: \"{sid} {t['id']} {v['thing']}\""
    elif t.get("work") and not t.get("good"):
        return f"nobody asked yet whether it is good. Find its weakest point, repair it, and record both: {command(sid, 'good')} {t['id']} \"the weakest point\" \"what was done about it\"."
    if t["fails"] >= 2 and skill_enabled(sid, "bug-free") and not is_open(sid, "bug-free"):
        return "This failed twice. Load bug-free before another try, and test the assumption both tries shared."
    return ""


@one_at_a_time
def result(sid, t, why, **more):
    t = {**t, **more, "state": "failed" if why else "passed", "why": why or "", "fails": t["fails"] + bool(why)}
    save(sid, t)
    if not why:
        note_file(sid, proved=(note_file(sid).get("proved") or 0) + 1)      # director's limit counts from the last real progress
    if why:
        return f"FAILED {t['id']}: {why}. Nothing new starts until this passes."
    hard = t["fails"] or (t.get("looks") or 0) > 1              # it went wrong before it went right, so there may be something to learn
    return f"PASSED {t['id']}: {t['check']}" + (
        f"\nThis went wrong before it went right. Would the same skill walk into it again? Then keep the lesson: {command(sid, 'learned')} SKILL \"what to do differently\" \"what showed it\". "
        "If it was chance, or any good worker knows it, keep nothing." if hard else "")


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


def lasts(t):
    return t["kind"] == "rule" and t.get("reach") not in NARROW


def seen(sid, t, *given, always="", test=""):
    if len(given) == 2:
        file, words = given
        full = str(Path(file).expanduser().resolve())
        why, found = "" if holds(full, words) else f"{file} doesn't hold those words", ""
        if not why and lasts(t) and skill_enabled(sid, "cobra"):
            import certify
            problems, found = certify.look(full, words, t.get("for") or "any", always, test)
            why = "; ".join(problems)
            if not why:
                workers.certified(full, words)
        return result(sid, t, why, file=full, words=words) + (f"\nCOBRA CERTIFIED. {found} Say so to the person." if found and not why else "")
    if lasts(t):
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
    plain, opt = options(argv[2:], "check", "skill", "reach", "home", "for", "expect", "work", "worker", "prompt", "always", "test", "examples")
    if verb == "take" and len(plain) in (1, 2):
        said = take(sid, plain[0], "".join(plain[1:]), opt.get("check", ""), opt.get("skill", ""), opt.get("reach", ""), opt.get("home", ""), opt.get("for", ""), opt.get("work", ""), opt.get("worker", ""), opt.get("prompt", ""), opt.get("examples", ""))
        print(said)
        return 0 if said.startswith("Ticket ") else 1
    if verb == "yes" and len(plain) == 1:
        problem = yes(sid, plain[0])
        return sys.exit(problem) if problem else print("Their order is there. Run that same call now; it opens once.")
    if verb in ("did", "not") and len(plain) == 3 and all(p.strip() for p in plain):
        problem = workers.answer(sid, plain[0], plain[1], verb == "did", plain[2])
        return sys.exit(problem) if problem else print(f"{plain[0]} {plain[1]}: {'done' if verb == 'did' else 'not this time'}, {plain[2]}")
    if verb == "learned" and len(plain) == 3:
        kept, told = workers.learn(plain[0].split(":")[-1], plain[1], plain[2])
        return print(told) if kept else sys.exit(told)
    if verb == "shown" and len(plain) in (1, 2):
        problem = shown(sid, *plain)
        return sys.exit(problem) if problem else print("Noted. Don't post that answer again.")
    if verb == "handed" and len(plain) == 1 and plain[0].strip():
        note_file(sid, handoff="")
        return print(f"Noted: {plain[0]}")
    if verb == "show":
        return print("\n".join(line(t) for t in tickets(sid)) or "no tickets")
    if verb == "again":
        said = [run(sid, t, t["run"], t.get("expect", "")) for t in tickets(sid) if t.get("run") and t["state"] in ("stale", "failed")]
        print("\n".join(said) or "nothing to run again")
        return int(any(s.startswith("FAILED") for s in said))
    t = find(sid, plain[0]) if plain else None
    if verb not in ("run", "seen", "good", "brief", "verdict", "wait", "drop") or not t or not all(p.strip() for p in plain) or len(plain) not in {"seen": (2, 3), "good": (3,), "brief": (1,), "verdict": (4,)}.get(verb, (2,)):
        sys.exit(f"no such command or ticket. Tickets: {', '.join(x['id'] for x in tickets(sid)) or 'none'}\n{__doc__}")
    if verb == "brief":
        return print(brief(sid, t))
    if verb == "verdict":
        problem = verdict(sid, t, *plain[1:])
        return sys.exit(problem) if problem else print(f"{t['id']}: {plain[1]}." + (" Given by the maker itself, not by fresh eyes. Say so." if find(sid, t["id"])["verdict"]["own"] else ""))
    if verb == "good":
        save(sid, {**t, "good": plain[1:]})
        return print(f"{t['id']}: weakest point \"{plain[1]}\", {plain[2]}. Now run its check.")
    if verb in ("wait", "drop"):
        save(sid, {**t, "state": "waiting" if verb == "wait" else "dropped", "why": plain[1]})
        return print(f"{t['id']} {'waits for the person' if verb == 'wait' else 'dropped'}: {plain[1]}. Tell them in your answer."
                     + (" Waiting is for taste, money, risk, something public or what only they know. For anything else, take the choice you would recommend, say so, and go on." if verb == "wait" else ""))
    said = not_yet(sid, t)
    if said:
        sys.exit(said)
    said = run(sid, t, plain[1], opt.get("expect", "")) if verb == "run" else seen(sid, t, *plain[1:], always=opt.get("always", ""), test=opt.get("test", ""))
    print(said)
    return 0 if said.startswith(("PASSED", "SEEN FAILING")) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
