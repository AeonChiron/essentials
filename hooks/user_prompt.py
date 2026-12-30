#!/usr/bin/env python3
"""Unified UserPromptSubmit hook for essentials.

Until the person has chosen how skills run in this chat (config.py), it only saves what they hand over, and says nothing except that
the question is open. After that, each reminder belongs to a skill and comes only while that skill is on.
Reads the chat transcript tail at most once per message, and stays silent when there is nothing to say:
- Saves handed-over repos, package links, or long pasted text to Projects/_handed-over/ and nudges internalize.
- On idle big chats: blocks once, writes a handoff note, and offers a new tab (zero tokens spent).
- On active big chats: calculates whether a new chat costs less and injects a one-line handoff note.
- Asks for a ticket for each message of the person (route.py), also inside a claude.ai project.
- Reminds Claude when a rebuilt prompt was missed on a message longer than a sentence or a project chat isn't filed.

Any problem ends in silence, so a message is never lost because of this script.
"""
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
from config import BREAK_MINUTES, HOME, NEW_TAB_TOKENS, PROJECTS, SEEN, note_file, skill_enabled

BREAK_TOKENS = 150_000
SUBJECT_TOKENS = 150_000
PART_TOKENS = 250_000
TAIL = 30_000_000           # chat files can pass 300 MB, so only the end is read whole
BLOCK = 16_000_000          # what comes before it is searched in pieces of this size
SWITCHES = (b'"Skill"', b"move_sessions", b"get_session", b"<command-name>", b"rewriting")     # for the lines that still count

SHORT = 18                  # one sentence up to this many words needs no prompt rebuild
TINY = 6                    # nor does a message this small, even in two sentences: "Yes. Do it."
FILE_AGAIN = 5              # messages before the filing note comes back
LONG = 2500                 # characters: longer than people type...
BLOCKS = 6                  # ...when it also has this many lines; dictated text comes in one or two

OUT = HOME / "handoffs"

REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
NOT_A_PERSON = (
    "<task-notification", "<side-sessions-event", "<ci-monitor-event", "<local-command", "<cross-session",
    "<agent-message", "<<", "Another Claude session", "[Request interrupted", "Stop hook feedback",
    "Base directory for this skill", "This session is being continued", "Caveat:", "[auto-continue]",
    "Background (from the session that started this one)", "Written by Claude",
    "<wake", "<relay", "<project_claude_message", "A message arrived in the bound thread",
)
SECRET = re.compile(r"(?<![\w/\\.-])[A-Za-z0-9_\-#+=]{40,}(?![\w/\\.-])")
REPO = re.compile(r"(?:github\.com|gitlab\.com|bitbucket\.org|codeberg\.org|huggingface\.co)/[\w.-]+/[\w.-]+", re.I)
PACKAGE = re.compile(r"npmjs\.com/package/|pypi\.org/project/|/plugin (?:install|marketplace)|claude plugin|\.(?:skill|plugin)\b", re.I)
# A paste ends at the closing tag with its own id, as in proof.py: another tag can stand inside it.
PASTED = re.compile(r'<pasted_content id="(\w+)"[^>]*>(?:[\s\S]*?</pasted_content id="\1"[^>]*>|[\s\S]*?</pasted_content>|[\s\S]*)|<pasted_content[^>]*>[\s\S]*?(?:</pasted_content[^>]*>|\Z)')
SENTENCE = re.compile(r"[.!?]+[\"')\]]*\s+|\n+")
REBUILDS = ("prompt-engineer", "essentials", "memory-engine")    # real work: opening one of these switches rebuilding on
TYPED = re.compile(r"/(?:essentials:)?(?:" + "|".join(REBUILDS) + r")(?!\S)")
STOP = re.compile(r"(?<!n't )(?<!n\u2019t )(?<!not )(?<!never )(?<![\"'\u201c\u2018])\bstop\s+rewriting\b", re.I)
PLAIN = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*")  # a word of ordinary writing
WORKS_ON = re.compile(
    r"""(?:(?:memory|project)\.py["']?|\$\{?\w+\}?["']?)\s+(?:start|brief|thread|new|look|topic|requests?|settle|check|recheck)\s+"""
    r"""("[^"]*"|'[^']*'|[^\s;&|)]+)"""
)
OPENS = re.compile(r"/(?:essentials:)?essentials(?!\S)")
MOVED = re.compile(r"\W*(?:moved\b(?!\W+0\b)|nothing to move)|.*\bis nested under\b|\s*$", re.I)     # a nested chat goes where its parent is


# What an instruction sounds like. Wide on purpose: a wrong hit costs one word to sort, a miss loses the person's wish.
COMMAND = re.compile(r"\b(?:(?:can|could|would) (?:i|you|we|he|it)|please|always|never|every ?time|whenever|from now on|should(?:n['\u2019]?t)?|must|make sure|ensure|i(?:['\u2019]d)? (?:want|like|need)|"
                     r"we (?:want|need|ought)|needs? to|ha(?:ve|s) to|let['\u2019]?s|don['\u2019]?t|stop|remember|include|add|change|fix|use|emphasi[sz]e?)\b", re.I)
MADE = re.compile(r"\*\*[^*\n]+\*\*|^#{1,4} |^\|.*\|$|^\s*[-*] \*\*", re.M)


def own_words(text):
    return PASTED.sub(" ", text).strip()


def machine_made(own):
    """Another model's text without paste marks around it: nobody types bold marks, headings and tables in a message.
    Length alone says nothing: a voice note runs past 2,500 characters too, but as one or two blocks of talk."""
    return len(MADE.findall(own)) >= 3 or len(own) > LONG and len(re.findall(r"\S[^\n]*", own)) >= BLOCKS


NEWS = 4        # how many new things from other chats are named; the rest is counted

LOGGED = """# Commands

Every instruction from the person, saved in their words by a script the moment it came in. `[ ]` isn't sorted yet; `[x]` says which requests came out of it.

"""


def flush(sid, project):
    """Write the instructions that wait for this chat into its project."""
    waiting = note_file(sid).get("commands") or []
    if waiting and (PROJECTS / project / "CONTEXT.md").is_file():
        lock = PROJECTS / "_meta" / "saving.lock"       # memory.py's own: while another chat saves, these wait here for the next moment
        lock.parent.mkdir(exist_ok=True)
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
        except OSError:
            if not lock.exists() or time.time() - lock.stat().st_mtime < 60:
                return
        try:
            write_commands(sid, project, waiting)
        finally:
            lock.unlink(missing_ok=True)


def write_commands(sid, project, waiting):
    if waiting:
        path = PROJECTS / project / "commands.md"
        text = path.read_text(encoding="utf-8") if path.is_file() else LOGGED
        number = max([int(n) for n in re.findall(r"^- \[.\] c(\d+) ", text, re.M)], default=0)
        for i, (day, said) in enumerate(waiting, 1):
            text += f'- [ ] c{number + i} {day} chat {sid[:8]}: "{said}"\n'
        path.write_text(text, encoding="utf-8", newline="\n")
        note_file(sid, commands=[])


def unsorted(project, sid):
    try:
        text = (PROJECTS / project / "commands.md").read_text(encoding="utf-8")
    except OSError:
        return []
    return re.findall(rf"^- \[ \] (c\d+) \S+ chat {sid[:8]}:", text, re.M)


def news(sid, project, mine="", quiet=False):
    """What the person said or decided in other chats of this project since this chat last looked. The first look only remembers.
    mine: what this chat wrote itself, so that isn't news. quiet: only remember that part."""
    read = lambda name: (PROJECTS / project / name).read_text(encoding="utf-8") if (PROJECTS / project / name).is_file() else ""
    bare = lambda text: re.sub(r"\W+", " ", text)        # quotes look different inside a tool call
    found = {number: said for number, chat, said in re.findall(r'^- \[.\] (c\d+) \S+ chat (\w+): "(.*)"', read("commands.md"), re.M) if chat != sid[:8]}
    for ln in re.findall(r"^- \[(?:decision|preference)\] (.+)$", read("CONTEXT.md"), re.M):
        found[bare(ln)[:40]] = re.sub(r" \((?:said|observed|assumed), as of .*$", "", ln)
    all_seen = note_file(sid).get("news") or {}
    seen = all_seen.get(project)
    mine = bare(mine)
    own = [k for k in found if len(k) > 9 and k in mine]
    if quiet and seen is None:
        return ""
    new = [] if seen is None else [k for k in found if k not in seen and k not in own]
    keep = [*(seen or []), *own] if quiet else list(found)
    note_file(sid, news={**all_seen, project: sorted(set(keep))})
    if quiet or not new:
        return ""
    more = f"\n- and {len(new) - NEWS} more" if len(new) > NEWS else ""
    return (f"New in {project}, from the person in other chats:\n" + "\n".join("- " + cut(found[k], 200) for k in new[-NEWS:]) + more +
            "\nHold your work against it. If it clashes with something approved here, say so before you go on; their newest word counts. "
            "Whole: commands.md and CONTEXT.md of the project.")


def needs_prompt(text):
    """Is it longer than a sentence, counting only what the person wrote?"""
    own = own_words(text)
    if machine_made(own):
        return False
    count = len(own.split())
    return count > SHORT or (count > TINY and len(SENTENCE.split(own)) > 1)


def words(content):
    if isinstance(content, list):
        content = "\n".join(b["text"] for b in content if isinstance(b, dict) and isinstance(b.get("text"), str) and b.get("type") == "text")
    text = REMINDER.sub("", content if isinstance(content, str) else "").strip()
    command = re.search(r"<command-name>/?([^<]*)</command-name>", text)
    if command:
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        text = f"/{command[1]} {args[1] if args else ''}".strip()
    return "" if text.startswith(NOT_A_PERSON) else SECRET.sub("[long code hidden]", text)


def by_person(r):
    """Did the person type this? Older records omit origin and count as theirs."""
    origin = r.get("origin") or {}
    return (not r.get("isMeta") and isinstance(origin, dict) and origin.get("kind", "human") == "human"
            and r.get("turnOrigin") in (None, "human"))


def their_message(r):
    """What the person wrote in this line of the record; empty when it is anything else. A message sent while Claude works is an attachment."""
    a = r.get("attachment") or {}
    if r.get("type") == "attachment" and a.get("type") == "queued_command":
        return words(a.get("prompt")) if by_person(a) else ""
    if r.get("type") == "user" and not r.get("isCompactSummary"):
        return words((r.get("message") or {}).get("content")) if by_person(r) else ""
    return ""


def prompts_in(text):
    """How many rebuilt prompts an answer shows: code blocks that hold plain writing, not a command, code or a table."""
    found = 0
    for part in text.split("```")[1::2]:
        label, _, body = part.partition("\n")
        plain = [w for w in body.split() if PLAIN.fullmatch(w.strip(".,;:!?()[]\"'*_`\u201c\u201d\u2018\u2019"))]
        written = body.lstrip("#*-> \n")[:1].isupper() or re.search(r"[.!?][\"')]*(?:\s|$)", body)
        found += (label.strip("` ").lower() in ("", "text", "txt", "md", "markdown", "prompt")
                  and len(plain) >= 5 and len(plain) >= .7 * len(re.findall(r"\S*\w\S*", body)) and bool(written))
    return found


def project_in(command, names):
    """The project that a command of memory.py or project.py works on, given as its folder, its path or its title."""
    found = ""
    if "memory.py" in command or "project.py" in command:
        for given in WORKS_ON.findall(command):
            last = re.split(r"[\\/]+", given.strip("\"'").rstrip("\\/"))[-1]
            plain = unicodedata.normalize("NFKD", last).encode("ascii", "ignore").decode().lower()
            slug = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:50].strip("-")      # slugify in memory.py
            found = next((n for n in (last, slug) if n in names), found)
    return found


def blocks(message):
    content = message.get("content") or []
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def read_tail(path):
    with open(path, "rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - TAIL - 1))
        lines = f.read().split(b"\n")
    for line in lines[1:] if size > TAIL else lines:
        try:
            yield json.loads(line)
        except ValueError:
            pass


def read_early(path, waiting):
    """What comes before that end: only the lines that can switch a reminder on or off, or that answer a call in `waiting`."""
    with open(path, "rb") as f:
        end = f.seek(0, 2) - TAIL
        f.seek(0)
        while f.tell() < end:
            part = f.read(min(BLOCK, end - f.tell()))
            if not part.endswith(b"\n"):
                part += f.readline()
            if not waiting and not any(s in part for s in SWITCHES):
                continue
            for line in part.split(b"\n"):
                if any(s in line for s in SWITCHES) or any(i.encode() in line for i in waiting):
                    try:
                        yield json.loads(line)
                    except ValueError:
                        pass


def first_time(name):
    """True once per name, even if two copies of this script run together."""
    SEEN.mkdir(parents=True, exist_ok=True)
    for old in SEEN.iterdir():
        try:
            if old.is_file() and time.time() - old.stat().st_mtime > 30 * 86400:
                old.unlink(missing_ok=True)
        except OSError:
            continue
    try:
        os.close(os.open(SEEN / re.sub(r"[^\w-]", "-", name), os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


def cut(text, limit):
    return text if len(text) <= limit else text[:limit].rstrip() + " [cut]"


def saving(tokens):
    """From skills/handoff/scripts/cost.py: how many percent less an ordinary next part costs in a new chat, and from how many
    messages of work on a new chat is cheaper. Both 0 when it isn't."""
    cost_dir = Path(__file__).resolve().parents[1] / "skills" / "handoff" / "scripts"
    if str(cost_dir) not in sys.path:
        sys.path.insert(0, str(cost_dir))
    import cost

    def less(messages):
        runs = [cost.ways(tokens, messages, read) for read in (15e3, 40e3)]
        return 1 - sum(r["one new chat"] / r["stay"] for r in runs) / len(runs)

    ordinary = sum(map(less, (3, 6, 12))) / 3
    if ordinary <= cost.TIE:
        return 0, 0
    return round(ordinary * 100), next(m for m in range(1, 13) if less(m) > cost.TIE)


def write_handoff(sid, transcript, prompt, said, files, answer, now):
    projects = []
    for f in files:
        try:
            name = Path(f).resolve().relative_to(PROJECTS.resolve()).parts[0]
        except (ValueError, IndexError):
            continue
        if (PROJECTS / name).is_dir() and name not in projects:
            projects.append(name)
    said = said[:-1] if said and said[-1] == prompt else said
    quote = lambda t: "> " + t.replace("\n", "\n> ")
    parts = [
        f"# Handoff, {now:%Y-%m-%d %H:%M}",
        "A script took this from the chat's record. No one has judged it, so check a line before acting on it.",
        "## Answer this first, it was never answered\n\n" + quote(prompt),
    ]
    if projects:
        parts.append("## Project\n\n" + "\n".join(f"- {PROJECTS / p}" for p in projects))
    if said:
        parts.append("## What the person said before that, oldest first\n\n" + "\n\n".join(quote(cut(t, 600)) for t in said[-5:]))
    if answer:
        parts.append("## Claude's last answer\n\n" + cut(SECRET.sub("[long code hidden]", answer), 3000))
    if files:
        parts.append("## Files changed last\n\n" + "\n".join(f"- {f}" for f in files[-15:]))
    parts.append(f"## The old chat\n\n{transcript}\n\nSearch it for one missing thing. Don't read it whole.")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{now:%Y-%m-%d-%H%M}-{sid[:8]}-{uuid4().hex[:10]}.md"
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return path


def check_handed_over(text, sid):
    repos = sorted({m.rstrip(".").removesuffix(".git") for m in REPO.findall(text)})
    if not (repos or PACKAGE.search(text) or "<pasted_content" in text or machine_made(own_words(text))):
        return None
    if not first_time(f"{sid}-saved-{hashlib.sha256(text.encode()).hexdigest()[:12]}"):
        return None
    folder = PROJECTS / "_handed-over"
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    path = folder / f"{now:%Y-%m-%d-%H%M%S}-{sid[:8]}-{uuid4().hex[:10]}.md"
    path.write_text(f"Source: the person's message (saved {now:%Y-%m-%d})\n\n{text}\n", encoding="utf-8")
    if repos:
        note_file(sid, repos=", ".join(repos)[:200], repos_asked=False)
    return (
        f"Handed over: this message holds {str(len(repos)) + ' repo(s)' if repos else 'something to take in'}, "
        f"saved whole in {path.as_posix()}. "
        "If the person wants it used, kept or built in, open the internalize skill with the Skill tool before any other work "
        "and do its \"First, save it\" part. If it is only a question or an example, answer it."
    )


def app_answer(content):
    """What an app tool gave back, as a dict; empty when it isn't one."""
    if isinstance(content, list):
        return next((d for d in map(app_answer, content) if d), {})
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except ValueError:
            return {}
    if isinstance(content, dict) and content.get("type") == "text":
        return app_answer(content.get("text"))
    return content if isinstance(content, dict) else {}


def group_state(content):
    answer = app_answer(content)
    return bool(answer["group"]) if "group" in answer else None


def usable(r):
    return (isinstance(r, dict) and not r.get("isSidechain") and isinstance(r.get("message") or {}, dict)
            and isinstance(r.get("attachment") or {}, dict))


def switch(r, c, waiting):
    """What holds for the whole chat, however long ago it happened: is rebuilding on, and is the chat filed?

    `waiting` holds the calls about filing whose answer hasn't come yet, because only the answer says whether it worked."""
    m = r.get("message") or {}
    text = own_words(their_message(r))
    if STOP.search(text):
        c["rebuild"], c["stopped"] = False, True
    elif TYPED.match(text):
        c["rebuild"], c["stopped"] = True, False
    for b in blocks(m):
        if b.get("type") == "tool_result" and b.get("tool_use_id") in waiting:
            to = waiting.pop(b["tool_use_id"])
            content = b.get("content")
            if b.get("is_error"):
                continue
            if to is None:
                state, me = group_state(content), app_answer(content).get("sessionId")
                c["filed"] = c["filed"] if state is None else state
                c["me"] = me if isinstance(me, str) and me else c["me"]
            elif MOVED.match(content if isinstance(content, str) else words(content)):
                c["filed"] = to
        elif b.get("type") == "tool_use" and isinstance(b.get("name"), str) and isinstance(b.get("input"), dict):
            name, given = b["name"], b["input"]
            if name == "AskUserQuestion" or name.endswith("wrap_up"):     # a button's words are Claude's, also when the person clicks it
                c.setdefault("labels", set()).update(re.findall(r'"label": "([^"]+)"', json.dumps(given, ensure_ascii=False)))
            if name == "Skill" and str(given.get("skill", "")).split(":")[-1] in REBUILDS:
                c["rebuild"] = not c["stopped"]         # only the person switches it on again
            elif name.endswith("move_sessions") and any(i in (given.get("session_ids") or []) for i in ("self", c["me"])):
                places = [given[k] for k in ("section_id", "group_id") if k in given]
                if b.get("id") and places:
                    waiting[b["id"]] = places[0] not in (None, "", "sessions")
            elif name.endswith("get_session") and given.get("session_id") in ("self", c["me"]) and b.get("id"):
                waiting[b["id"]] = None


def asks_new_work(name, given):
    """Is this the question that config.before_new_work describes? The person sees it once in a chat."""
    return name == "AskUserQuestion" and '"New work"' in json.dumps(given)


def scan_transcript(path, prompt):
    """Single-pass scan over the transcript for both handoff (moment) and standing-rule (skipped) state."""
    names = [p.name for p in PROJECTS.iterdir() if p.is_dir() and p.name[0] not in "._"] if PROJECTS.is_dir() else []
    # moment state
    said, files, answer, tokens, last, summaries = [], [], "", 0, None, 0
    # skipped state
    c = {"rebuild": False, "stopped": False, "project": "", "filed": False, "me": "self", "working": False, "messages": 0, "new_work": False}
    turn, waiting, reply, tools = {"asked": [], "shown": 0, "owed": 0}, {}, None, False

    for r in read_early(path, waiting):
        if usable(r) and not r.get("isMeta"):
            switch(r, c, waiting)

    for r in read_tail(path):
        if not usable(r):
            continue
        kind, m = r.get("type"), r.get("message") or {}
        if r.get("subtype") == "compact_boundary":
            tokens, last, tools, reply = 0, None, False, None
            turn = {"asked": [], "shown": 0, "owed": 0}
            waiting.clear()
            summaries += 1
            continue
        if r.get("isMeta"):
            continue

        text = their_message(r)
        if text:
            said.append(text)
            if kind == "attachment":
                turn["asked"].append(text)
                c["messages"] += 1
            elif not (text == prompt and not tools and reply):
                # The reminder is silent at a short message, so what was missed before it is still owed at the next one.
                missed = max(0, turn["owed"] + sum(map(needs_prompt, turn["asked"])) - turn["shown"])
                turn = {"asked": [text], "shown": 0, "owed": 0 if needs_prompt(text) or not c["rebuild"] else missed}
                c["messages"] += 1
        switch(r, c, waiting)
        if kind == "assistant":
            if str(m.get("model", "")).startswith("<"):
                continue
            u = m.get("usage") or {}
            if isinstance(u, dict):
                counts = [u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")]
                if all(type(n) is int and n >= 0 for n in counts):
                    tokens = sum(counts) or tokens
            last = r.get("timestamp") or last
            if m.get("id") != reply:
                reply, tools = m.get("id"), False
            for b in blocks(m):
                btype = b.get("type")
                if btype == "text":
                    t = b.get("text", "")
                    if not isinstance(t, str):
                        continue
                    if t.strip():
                        answer = t.strip()
                    turn["shown"] += prompts_in(t)
                elif btype == "tool_use":
                    tools, name, given = True, b.get("name", ""), b.get("input") or {}
                    if not isinstance(name, str) or not isinstance(given, dict):
                        continue
                    if asks_new_work(name, given):
                        c["new_work"] = True
                    elif name in ("Edit", "Write", "NotebookEdit"):
                        p = given.get("file_path") or given.get("notebook_path")
                        if isinstance(p, str) and p:
                            files = [f for f in files if f != p] + [p]
                    elif name in ("Bash", "PowerShell"):
                        c["project"] = project_in(str(given.get("command", "")), names) or c["project"]

    c["working"] = tools
    c["asked"] = turn["owed"] + sum(map(needs_prompt, turn["asked"]))
    c["shown"] = turn["shown"]
    return (said, files, answer, tokens, last, summaries), c


def skipped_notes(c, prompt, sid):
    out = []
    if skill_enabled(sid, "coordinator2") and c["messages"] and not prompt.startswith("/") and len(own_words(prompt).split()) > 2:     # Claude judges what a correction is; words like "no" don't show it
        out.append("If this message corrects or criticizes something a skill led to: fix the work, then follow \"On the spot\" in the coordinator2 skill, which updates that skill in this turn unless its header says otherwise.")
    if skill_enabled(sid, "prompt-engineer") and c["rebuild"] and needs_prompt(prompt) and not STOP.search(own_words(prompt)):
        if c["working"]:
            note = (
                "Rebuilt prompt: this message came in while you work. Put it, rebuilt and whole, at the top of your closing message. "
                + ("Between steps only about 250 characters reach the person as you wrote them." if config.desktop() else "")
            )
            if first_time(f"{sid}-prompt-{c['messages']}"):
                out.append(note)
        elif c["shown"] < c["asked"]:
            note = (
                f"Rebuilt prompt: in your last answers {c['asked'] - c['shown']} of {c['asked']} messages reached the person without one. "
                "If you work before you answer this one, put its prompt at the top of the closing message, where it arrives whole."
            )
            if first_time(f"{sid}-prompt-{c['messages']}"):
                out.append(note)
    if c["project"] and not c["filed"] and config.desktop() and skill_enabled(sid, "handoff"):
        note = (
            f"Not filed: this chat works on {c['project']} and isn't known to be in a sidebar section. Look with get_session \"self\". "
            "If its group is null, file it now, by \"File it\" in the handoff skill."
        )
        if first_time(f"{sid}-file-{c['messages'] // FILE_AGAIN}"):
            out.append(note)
    return out


def main():
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    import route
    raw = event.get("prompt", "")
    sid, transcript = event.get("session_id", ""), event.get("transcript_path", "")
    prompt = words(raw)
    person = prompt or SECRET.sub("[long code hidden]", route.person_in_wake(raw))
    ticket = route.new_message(sid, person, project=not prompt) if person and isinstance(sid, str) and re.fullmatch(r"[\w-]+", sid) else ""
    if ticket and not prompt:       # a message in a project: only the sorting works there, the other notes need the chat's record
        say(ticket)
        return
    if not prompt or not isinstance(sid, str) or not re.fullmatch(r"[\w-]+", sid):
        return

    handed = check_handed_over(prompt, sid)
    if handed:
        note_file(sid, handed=handed)
    if OPENS.match(prompt):         # typed, so no tool call will open it
        import rules
        notes = [rules.open_essentials(sid)]
    elif config.session_state(sid)["skill_mode"] == "pending":
        notes = [config.choice_note(sid)]
    else:
        notes = []
    if config.session_state(sid)["skill_mode"] in config.ACTIVE:
        if handed and skill_enabled(sid, "internalize"):
            note_file(sid, handed="")
            notes.append(handed)
        more = reminders(prompt, sid, transcript)
        if more is None:            # the message was stopped, and the person was told why
            return
        notes += [ticket] * bool(ticket) + more
    if notes:
        say("\n".join(notes))


def say(text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}))


def reminders(prompt, sid, transcript):
    """The notes for this message from the skills that are on, or None when it was blocked."""
    notes, big = [], ""
    asks = skill_enabled(sid, "memory-engine") and needs_prompt(prompt) and COMMAND.search(own_words(prompt))
    if os.path.isfile(transcript):
        (said, files, answer, tokens, last, summaries), c = scan_transcript(transcript, prompt)

        choice = config.new_work(sid)
        if choice != "stay" and skill_enabled(sid, "handoff") and not prompt.lower().startswith("/handoff") and last and tokens >= min(BREAK_TOKENS, SUBJECT_TOKENS):
            try:
                stamp = datetime.fromisoformat(last.replace("Z", "+00:00"))
                idle = (datetime.now(timezone.utc) - stamp).total_seconds() / 60
            except (ValueError, AttributeError, TypeError):
                idle = None
            size = f"{round(tokens / 1000)}k tokens"
            if idle is None:
                pass
            elif idle >= BREAK_MINUTES and tokens >= BREAK_TOKENS:
                if first_time(f"{sid}-break-{last}"):
                    path = write_handoff(sid, transcript, prompt, said, files, answer, datetime.now()).as_posix()
                    away = f"{int(idle // 60)} h {int(idle % 60)} min" if idle < 2880 else f"{int(idle // 1440)} days"
                    print(json.dumps({
                        "decision": "block",
                        "reason": (
                            f"This chat is big ({size}) and was idle for {away}, so Claude would have to process all of it again. "
                            f"That costs about {tokens / NEW_TAB_TOKENS:.0f} times as much as starting a new tab.\n\n"
                            f"New tab: paste this there. Your message is already in it.\n/handoff pick up {path}\n\n"
                            "Stay here: send your message again."
                        ),
                    }))
                    return None
            else:
                note, (less, enough) = None, saving(tokens)
                if tokens >= PART_TOKENS and less:
                    big = size
                    first = config.before_new_work(sid, c["new_work"])
                    if first_time(f"{sid}-open-{summaries}-{tokens // 25_000}"):
                        note = (
                            f"OPEN: a new chat would cost about {less}% less for an ordinary next part. Finish and save the part you are on. "
                            "A message that asks for something new, instead of correcting or finishing that part, starts the next part: before you begin it, "
                            f"{first}. "
                            + (f"New work of fewer than about {enough} messages, such as a question, stays here, where it costs less. " if enough > 1 else "")
                            + ("Tell the person now, in one line, that the next part will get a new chat and why." if choice == "open" else "")
                        )
                    else:       # said before, but this message may be the one that starts the new part
                        note = f"still OPEN, about {less}% less in a new chat. Something new: first {config.NEW_WORK[choice or 'open'] if choice or c['new_work'] else 'ask how new work should run, as the OPEN note says'}. The same part: carry on."
                elif tokens >= PART_TOKENS:
                    if first_time(f"{sid}-part-{summaries}"):
                        note = "STAY: a new chat would cost about the same or more. Tell the person so in one line."
                elif first_time(f"{sid}-subject-{summaries}"):
                    note = (
                        "Only if this message starts a different subject or project: " + ("ask them in one short question whether it gets a new chat. "
                        if choice == "ask" else "load the handoff skill, and tell the person in one line whether you open a new chat or stay. ") + "Otherwise carry on and don't mention this."
                    )
                if note:
                    notes.append(f"Handoff moment: this chat is at {size}. {note}")

        host = config.session_state(sid)["host"]
        if host and c["messages"] and c["messages"] % config.HOST_AGAIN == 0:
            notes.append(config.host_page(host)[1])
        notes.extend(skipped_notes(c, prompt, sid))
        before = note_file(sid)
        note_file(sid, open=big, long=needs_prompt(prompt), asked=bool(c["working"] and before.get("asked")), plan=bool(c["working"] and before.get("plan")))
        asks = asks and prompt.split("\n", 1)[0].strip() not in c.get("labels", ())
    else:
        c = {"project": ""}
        note_file(sid, open="", asked=False, plan=False)
    if asks:
        said = " ".join(own_words(prompt).split()).replace('"', "'")
        note_file(sid, commands=(note_file(sid).get("commands") or []) + [[f"{datetime.now():%Y-%m-%d}", cut(said, 6000)]])
    if c["project"] and skill_enabled(sid, "memory-engine"):
        flush(sid, c["project"])
        told = news(sid, c["project"])
        if told:
            notes.append(told)
    return notes


if __name__ == "__main__":
    try:
        main()
    except Exception:
        config.log_error("user_prompt.py")
