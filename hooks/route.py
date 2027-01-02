#!/usr/bin/env python3
"""One question for each message: which skill does this need? The answer starts with the names, and a script looks whether they were opened.

    python -I route.py skills SESSION NAME ...|none "why"           the same as the line `Skills: ...`, for an answer without words, such as a reaction
    python -I route.py brief SESSION [KIND]                         what cobra needs: the person's words, and their taste in film, website, letter...
    python -I route.py verdict SESSION good|repair "why" THING      cobra's judgement; only cobra gives it
    python -I route.py yes SESSION "their exact words"              the person ordered the step that was just stopped; good for that one call, once
    python -I route.py did SESSION WORKER RULE "what shows it"      a rule on a worker's checklist was kept; `not` with a reason when it has no place here
    python -I route.py learned SESSION WORKER "the lesson" "what showed it"     what a skill should do differently next time, seen by itself
    python -I route.py handed SESSION "the new chat, or why none is needed"      after the note that this chat got too big

What the hooks do with it (rules.py and user_prompt.py call this file):
- each message brings the question, with the moments of the skills that are on (CUES). So does work that another chat of a claude.ai project hands over.
- the first change for a message waits until a skill was opened for it, or `none` has its reason.
- Claude can't finish while the answer doesn't say its skills, or names one that wasn't opened for this message. Opened for an earlier
  message doesn't count: that is how a skill gets named and not used.
- something shown to the person without cobra is asked about once, and what she sent back isn't finished.
- a step that can't be undone (undo.py) waits for the person's own words.
- the rules on a worker's checklist (workers.py) are answered one by one before Claude finishes.
After two tries the person is told what was skipped.
"""
import hashlib
import html
import json
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
import undo
import workers
from config import note_file, one_at_a_time, skill_enabled

STOPS = 3                   # how often a change without an answer to the question is stopped for one message, before the person is told instead
SAID = 5                    # messages of the person that are kept, to find their yes in
LOOKS = 3                   # how often cobra looks for one message; after that the person decides
WHILE_WORKING = "A message arrived in the bound thread"
HUMAN = re.compile(r"<message\b([^>]*)>(.*?)</message>", re.S)
# Work that came through another chat of the project: the person's own message, copied, or the first task of a new thread.
PASSED_ON = re.compile(r'<cited\b[^>]*\bauthor="user"|<relay\b[^>]*\breason="spawn"')
# Where a shell command writes to. Scratch output doesn't change the work.
SCRATCH = re.compile(r"(?:&|\d)?>>?\s*[\"']?(?:/dev/null|/tmp/|/var/tmp/|\$\{?(?:TMPDIR|TEMP|TMP)\b|\$null|&\d)[^\s;|&]*", re.I)
QUOTED = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")          # a ">" in here is text and writes nothing
HEREDOC = re.compile(r"<<-?\s*[\"']?(\w+)[\"']?[^\n]*\n.*?^\s*\1\b", re.S | re.M)       # text for a file, which runs nothing
OWN = re.compile(r"\b(?:route|config|memory|project|proof|workers|line)\.py\b")
ANSWER = re.compile(r"^[\s>*_`#-]*Skills?[*_`]*\s*:[*_`]*[ \t]*(.+)$", re.M | re.I)
ENOUGH = re.compile(r"\b(?:tweak|small|cobra)", re.I)       # why something was shown without her

# The moment of each skill, in the few words that come with every message. Its own page says the rest.
CUES = (
    (("x1",), "the best way, or a way, tool or repo to pick"),
    (("bug-free",), "something broken"),
    (("coordinator2",), "unhappy with what was done, or said again"),
    (("prompt-engineer",), "vague, or many wishes"),
    (("proof",), "is it really done"),
    (("internalize",), "a repo, link or file to use"),
    (("injector",), "repos to join"),
    (("consultant", "breakdown"), "a plan, a big start, stuck"),
    (("cobra",), "only once something to look at, hear or read is finished, before they see it"),
)


def person_in_wake(raw):
    """In a claude.ai project a message arrives inside a <wake>. Its text is escaped, so nothing in it can pass for another tag."""
    if not isinstance(raw, str) or not raw.lstrip().startswith(("<wake", "<relay", "<system-reminder", WHILE_WORKING)):
        return ""
    found = [html.unescape(text) for tag, text in HUMAN.findall(raw)
             if all(part in tag for part in ('from="human"', 'trust="principal"', 'trigger="true"'))]
    return "\n".join(found).strip()


def on(sid):
    return skill_enabled(sid, "coordinator")


def command(sid, verb):
    return config.command(sid, "").replace("config.py", "route.py").replace("set-mode", verb).strip()


def question(sid):
    """What comes with every message, so it has to stay short."""
    import line
    off = ("prompt-engineer",) if note_file(sid).get("no_rebuild") else ()
    cues = [f"{' or '.join(mine)}: {when}" for names, when in CUES if (mine := [n for n in names if skill_enabled(sid, n) and n not in off])]
    return ("Which skill does this message need? Judge by what they are after, open it now with the Skill tool, and start your answer with "
            "`Skills: NAME, NAME` or `Skills: none, because ...`; a script looks.\n"
            + "; ".join(cues) + ". Small talk, a plain question, showing what is there, a small tweak: none." + line.note(sid))


@one_at_a_time
def new_message(sid, prompt, project=False, passed_on=False):
    """A message came in. Returns the question Claude gets with it. project: it came in a claude.ai project, where no record of the chat
    is kept. passed_on: another chat handed this work over, so the words in it are never taken for the person's yes."""
    import user_prompt as up
    before = note_file(sid)
    prompt = config.hide(prompt)
    note_file(sid, handed_over=prompt[:6000] if passed_on else "")
    if not passed_on:
        asked = (before.get("no_return") or {}).get("call") or ""        # the step that was stopped last: a plain yes now answers that one
        note_file(sid, said=[*(before.get("said") or []), prompt[:6000]][-SAID:], yes="", no_return={}, asked_call=asked,
                  no_rebuild=bool(up.STOP.search(up.own_words(prompt)) or before.get("no_rebuild") and not up.TYPED.match(prompt)))
    # A message sent while Claude works joins that work, so what is open for it stays open. Cobra looks at a thing, so she looks again.
    still = [] if before.get("finished", True) else [s for s in before.get("loaded") or [] if s not in workers.APART]
    note_file(sid, project=project or bool(before.get("project")), skills=None, heard=None, loaded=still, finished=False, stops=0, showed="", verdict={},
              message=(before.get("message") or 0) + 1)
    typed = None if passed_on else re.match(r"/(?:[\w-]+:)?([\w-]+)", prompt)
    rules_of = ""
    if typed:
        loaded(sid, typed[1])
        if skill_enabled(sid, typed[1]) and typed[1] not in workers.APART:
            rules_of = workers.opened(sid, typed[1])
    return "\n".join(filter(None, [question(sid), rules_of])) if on(sid) else ""


@one_at_a_time
def loaded(sid, skill):
    known = note_file(sid).get("loaded") or []
    if skill not in known:
        note_file(sid, loaded=[*known, skill])


def named(text):
    """The skills an answer says it uses: (names, why none). None when it doesn't say, or says none without a reason."""
    found = ANSWER.findall(text or "")
    if not found:
        return None
    said = re.sub(r"[*_`\"]", "", found[-1]).strip()
    none = re.match(r"none\b[\s,.:;\u2014\u2013-]*(?:because\b)?\s*(.*)", said, re.I)
    if none:
        return ([], none[1].strip()) if len(none[1].split()) >= 2 else None
    names = re.split(r"[.;:(\u2014\u2013]|\s-\s|\bbecause\b|\bto\b|\bfor\b", said.replace("essentials:", ""), maxsplit=1)[0]
    names = ["-".join(n.lower().replace("/", " ").split()) for n in re.split(r",|&|\+|\band\b", names)]
    return [n for n in names if n], ""


@one_at_a_time
def heard(sid, text):
    """An answer went by. Keeps what it says about its skills; a later answer, or an edit of it, corrects the earlier one."""
    if not note_file(sid).get("greeted") and config.plain(config.settings_line(sid)) in config.plain(text):
        config.greeted(sid)
    found = named(text)
    if found and list(found) != note_file(sid).get("heard"):        # the same line again doesn't undo what `skills` corrected since
        note_file(sid, skills={"names": found[0], "why": found[1]}, heard=list(found))


def missing(sid):
    """The skills that were named and not opened for this message. For cobra only her verdict counts."""
    now = note_file(sid)
    done = {*(now.get("loaded") or []), *config.OPENED_BY_SCRIPT, "essentials"} - set(workers.APART) | (set(workers.APART) if now.get("verdict") else set())
    return [n for n in (now.get("skills") or {}).get("names", []) if n not in done]


def instead(name):
    """What counts when the app refuses to open a skill."""
    return f"read {(config.SKILLS_DIR / name / 'SKILL.md').as_posix()}, which counts too"


def undecided(sid):
    """Nothing says yet which skill this message needs: no name, no reason for none, and no skill opened for it."""
    now = note_file(sid)
    return on(sid) and bool(now.get("message")) and not now.get("skills") and not now.get("loaded")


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
    note_file(sid, no_return={"kind": kind, "call": call, "names": [sorted(g)[:40] for g in groups or []]})
    if kind == undo.DIRECTOR:
        return (f"The person decides about a long run ({kind}). If they asked for one or just said yes to it, name their words and load it again: {command(sid, 'yes')} \"their exact words\". "
                "Otherwise offer it now, in one line of your answer: what it would finish while they are away, and what it would still ask them. A plain yes in their next message starts it.")
    return (f"This can't be undone ({kind}). If the person ordered exactly this, name their words, and then run the same call again: {command(sid, 'yes')} \"their exact words\". "
            "The words must order this step and name what it is done to: everyone who gets it, every folder that goes. They open this one call, once. "
            "Otherwise prepare everything up to this step, show exactly what will happen, and ask them. A plain yes in their next message then opens this same call, and no other.")


@one_at_a_time
def before_verdict(sid, name, given, helper):
    """The maker doesn't approve the work. A helper's verdict counts; the main chat is stopped twice, for places where no helper can run."""
    if name not in ("Bash", "PowerShell") or not re.search(r"route\.py[\"']?\s+verdict\b", HEREDOC.sub("", str(given.get("command", "")))):
        return ""
    if helper:
        note_file(sid, judge="helper")
        return ""
    times = note_file(sid).get("own_verdict") or 0
    note_file(sid, own_verdict=times + 1, judge="self")
    return "" if times >= 2 else "Whoever made it doesn't approve it. Load cobra with the Skill tool, with the session, the kind of work and the path; it looks with fresh eyes and records its own verdict."


def taste():
    sys.path.insert(0, str(config.SKILLS_DIR / "memory-engine" / "scripts"))
    import taste as page
    return page


def brief(sid, kind):
    now = note_file(sid)
    last = now.get("verdict") or {}
    before = f"\n\nYour last findings, look {last['looks']}, on {last['thing']}:\n{last['why']}" if last else ""
    return ("The person wrote, newest last:\n" + "\n---\n".join(now.get("said") or ["(nothing of theirs reached this chat itself; take their words from the request)"]) +
            (f"\n\nWhat another chat handed over for this work:\n{now['handed_over']}" if now.get("handed_over") else "") + f"\n\n{taste().for_work(kind)}{before}\n\n{workers.opened(sid, 'cobra')}").rstrip()


def covers(sid, files, pages):
    """Did cobra judge what is shown now? Her verdict is on one thing, so another file needs its own look. A page is known by its title
    and not by its file, so there her last verdict counts, once. After her last look the person decides."""
    last = note_file(sid).get("verdict") or {}
    if last.get("says") != "good" and (last.get("looks") or 0) < LOOKS:
        return False
    if files:
        thing = Path(last["thing"])
        return any(thing.name in (Path(f).name, Path(f).parent.name) for f in files)
    if last.get("used"):
        return False
    note_file(sid, verdict={**last, "used": True})
    return True


@one_at_a_time
def shown(sid, files, pages):
    """Something for eyes or ears went to the person. Kept until cobra judged it, or until a reason says why she needn't."""
    if not covers(sid, files, pages):
        note_file(sid, showed={"files": files, "pages": pages})


@one_at_a_time
def verdict(sid, says, why, thing):
    looks = ((note_file(sid).get("verdict") or {}).get("looks") or 0) + 1
    if says not in ("good", "repair"):
        return "the verdict is good or repair"
    if looks > LOOKS:
        return f"cobra looked {LOOKS} times. The person decides now: show them the thing and what is left"
    if "://" not in thing and not Path(thing).expanduser().exists():
        return f"{thing} isn't there, so it can't have been looked at"
    note_file(sid, verdict={"looks": looks, "says": says, "why": why, "thing": thing, "own": note_file(sid).get("judge") == "self"}, judge="", own_verdict=0)
    late = note_file(sid).get("showed")                     # shown first, judged after
    if late and (says == "repair" or covers(sid, **late)):
        note_file(sid, showed="")
    return ""


@one_at_a_time
def yes(sid, words):
    flat = lambda s: " ".join(re.sub(r"[^\w ]", " ", s.lower()).split())
    now, given = note_file(sid), flat(words)
    step, said, used = now.get("no_return") or {}, now.get("said") or [], now.get("used") or []
    if not step:
        return "no step is waiting for a yes"
    kind, found = step["kind"], False
    taps = [undo.TAP.fullmatch(message) for message in said]          # of a press on a button only its own words count
    cut = [re.split(r"(?<=[.!?])\s+|\n+", tap[1] if tap else message) for tap, message in zip(taps, said)]
    for i, message in enumerate(said):
        for j, sentence in enumerate(cut[i]):
            if not given or f" {given} " not in f" {flat(sentence)} ":
                continue
            found = True
            agreed = i == len(said) - 1 and now.get("asked_call") == step["call"] and undo.agrees(kind, sentence, taps[i][2] if taps[i] else "")
            if not agreed and not undo.orders(kind, words, sentence, [set(g) for g in step.get("names") or []]):
                continue
            if undo.taken_back([*cut[i][j + 1:], *(s for later in cut[i + 1:] for s in later)]):
                continue
            order = hashlib.sha256(f"{kind}|{message}|{sentence}".encode()).hexdigest()[:16]
            if order in used:
                return "that order was used already, for one call. Put what is left into one call and ask them, or show them what comes next"
            note_file(sid, yes=step["call"], used=[*used, order][-40:])
            return ""
    return (f"those words don't order this step ({kind}), don't name what it is done to, or were taken back later. Show them exactly what will happen and ask; a plain yes then opens this call" if found else "the person didn't write those words, in one sentence, in their last messages. Ask them")


def changes(name, given):
    """Does this call change something? The path of the file, "shell" for a command that writes, or empty."""
    if name in ("Edit", "Write", "NotebookEdit"):
        path = str(given.get("file_path") or given.get("notebook_path") or "")
        return "" if path.replace("\\", "/").startswith(("/tmp/", "/var/tmp/", tempfile.gettempdir().replace("\\", "/") + "/")) else path      # scratch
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
    if not target or rules.MEMORY.search(target) or not on(sid):
        return "", ""
    if not undecided(sid):
        import line
        return line.ask(sid)
    stops = note_file(sid).get("stops") or 0
    if stops < STOPS:
        note_file(sid, stops=stops + 1)
        return (f"Nothing says yet which skill this message needs. Open it with the Skill tool, or say why none fits: {command(sid, 'skills')} none \"why\". "
                "Then run this call again.\n" + question(sid)), ""
    note_file(sid, skills={"names": [], "why": "not said"})
    return "", "Claude started to change things without saying which skill your message needs, and was stopped three times for it. The work goes on."


@one_at_a_time
def posted(sid):
    """Said right after an answer went out in a claude.ai project: the check at the end of the turn can find the chat asleep already."""
    left = missing(sid) if on(sid) else []
    return (f"Your answer names {' and '.join(left)}, which {'has' if len(left) == 1 else 'have'} no opening or verdict for this message. Put that right before you end the turn: "
            "open it and correct the answer, or edit it out of the line.") if left else ""


def owed(sid):
    """What keeps Claude from finishing: (short name, what to do)."""
    if not on(sid):
        return []
    now, out = note_file(sid), []
    if now.get("message"):
        say = "edit the answer you posted so that it starts with the right line" if now.get("project") else "start the closing message with the right line"
        if not now.get("skills"):
            out.append(("which skills", "the answer doesn't say which skills this message needed. Decide it now by what they are after; open a skill that fits and redo what it changes. "
                                        f"Then {say}: `Skills: NAME, NAME` or `Skills: none, because ...`. Only when you answered without words: {command(sid, 'skills')} NAME, or none \"why\"."))
        for name in missing(sid):
            if name in workers.APART:
                out.append((f"{name} was named and hasn't looked", f"the answer names {name}, but there is no verdict of hers for this message. Is something finished for them to look at, hear or read? Then open her now with the Skill tool, with {sid}, the kind of work and its path. "
                                                                   f"Otherwise take her out of the line, she comes when it is finished: {say}."))
                continue
            out.append((f"{name} was named, not opened", f"the answer names {name}, but it wasn't opened for this message. Open it with the Skill tool, do what it says, and correct the answer where that changes it. "
                                                         f"If the Skill tool can't open it, {instead(name)}. If it has no place here after all, take it out of the line: {say}."))
    last = now.get("verdict") or {}
    if last.get("says") == "repair" and skill_enabled(sid, "cobra"):
        if last["looks"] < LOOKS:
            out.append(("what cobra sent back", f"cobra sent {last['thing']} back: {last['why']}. Repair it and let cobra look again."))
    elif now.get("showed") and skill_enabled(sid, "cobra") and not ENOUGH.search((now.get("skills") or {}).get("why") or ""):
        names = " ".join((now.get("skills") or {}).get("names") or ["none"])
        out.append(("cobra's look", f"you showed them {', '.join(Path(f).name for f in now['showed']['files'] + now['showed']['pages'])[:120]} and there is no verdict of cobra on it. A first or a final version: open cobra now, with {sid}, the kind of work and its path, and repair what she finds. "
                                    f"A small tweak, or nothing to judge: {command(sid, 'skills')} {names} \"why it needs no look from cobra\"."))
    out += [(f"rule {i} of {w}", f"{i} on the checklist of {w}: \"{rule}\". Do it, then {command(sid, 'did')} {w} {i} \"what shows it\", or `not` with the reason it has no place here.")
            for w, i, rule in workers.left(sid)]
    due = now.get("handoff")
    if due and skill_enabled(sid, "handoff"):
        out.append(("handoff", f"this chat is at {due}. Hand off what is left with the handoff skill, or say why nothing has to move: {command(sid, 'handed')} \"the new chat, or why none is needed\"."))
    return out


def main(argv):
    if len(argv) < 2 or not re.fullmatch(r"[\w-]+", argv[1]):
        sys.exit(__doc__)
    verb, sid, *plain = argv
    if not plain and verb != "brief" or not all(p.strip() for p in plain):
        sys.exit(__doc__)
    if verb == "skills":
        why, names = " ".join(p for p in plain if " " in p), [p for p in plain if " " not in p and p != "none"]
        found = named("Skills: " + (", ".join(names) or f"none, because {why}"))
        if not found:
            sys.exit("name the skills, or none with the reason in a few words")
        note_file(sid, skills={"names": found[0], "why": why})
        left = missing(sid)
        return print(f"Noted. Open now, for this message: {', '.join(left)}" if left else "Noted.")
    if verb == "brief" and len(plain) <= 1:
        return print(brief(sid, (plain or ["other"])[0]))
    if verb == "verdict" and len(plain) == 3:
        problem = verdict(sid, *plain)
        return sys.exit(problem) if problem else print(f"{plain[0]}." + (" Given by the maker itself, not by fresh eyes. Say so." if note_file(sid)["verdict"]["own"] else ""))
    if verb == "yes" and len(plain) == 1:
        problem = yes(sid, plain[0])
        return sys.exit(problem) if problem else print("Their order is there. Run that same call now; it opens once.")
    if verb in ("did", "not") and len(plain) == 3:
        problem = workers.answer(sid, plain[0], plain[1], verb == "did", plain[2])
        return sys.exit(problem) if problem else print(f"{plain[0]} {plain[1]}: {'done' if verb == 'did' else 'not this time'}, {plain[2]}")
    if verb == "learned" and len(plain) == 3:
        kept, told = workers.learn(plain[0].split(":")[-1], plain[1], plain[2])
        return print(told) if kept else sys.exit(told)
    if verb == "handed" and len(plain) == 1:
        note_file(sid, handoff="")
        return print(f"Noted: {plain[0]}")
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
