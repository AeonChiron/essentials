#!/usr/bin/env python3
"""Break each rule on purpose, in the real Codex, and see it caught. Then take the check away and see the test fail.

    python -I run.py            every test, and every test again with its check removed
    python -I run.py NAME ...   only these
    python -I run.py --part 1/2 the first half, so that GitHub can run both halves at once

Costs nothing: a pretend GPT on this PC answers (fake_model.py). Everything happens in a throwaway home folder, so the
person's Codex, projects and settings are never read or changed.
"""
import base64
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fake_model import Fake  # noqa: E402

DIST = HERE.parent / "raw" / "dist"
LAST_LINE = "Installing one needs the person's yes."      # the end of token-optimization's page
CODEX = shutil.which("codex")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def wipe(folder):
    """Also the write-protected files and the long paths Windows otherwise leaves behind."""
    def again(remove, path, _):
        try:
            os.chmod(path, 0o700)
            remove(path)
        except OSError:
            pass
    shutil.rmtree(("\\\\?\\" if os.name == "nt" else "") + str(folder), onerror=again)


class Pc:
    """A PC with only the pack on it. Installed once, by Codex itself; every test gets a copy."""
    first = None

    def __init__(self, faults=()):
        self.root = Path(tempfile.mkdtemp(prefix="essentials-codex-"))
        if Pc.first:
            shutil.copytree(Pc.first.root, self.root, dirs_exist_ok=True)
        self.home, self.work = self.root / "user", self.root / "work"
        self.codex = self.home / ".codex"
        for d in () if Pc.first else (self.codex, self.work, self.home / "Projects", self.home / ".claude" / "skills" / "old-skill", self.home / ".claude" / "handoffs" / "seen"):
            d.mkdir(parents=True)
        self.old_skill = self.home / ".claude/skills/old-skill/SKILL.md"
        self.old_skill.write_text("---\nname: old-skill\ndescription: old\n---\nOld text.\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX", "PLUGIN", "PROJECTS"))}
        self.env.update(USERPROFILE=str(self.home), HOME=str(self.home), CODEX_HOME=str(self.codex), FAKE_KEY="x")
        # No way to the internet: else every new Codex home downloads OpenAI's whole plugin catalogue first (30 MB).
        self.env.update(dict.fromkeys(("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY"), "http://127.0.0.1:9"), NO_PROXY="127.0.0.1,localhost")
        for cmd in () if Pc.first else (["marketplace", "add", str(DIST)], ["add", "essentials@essentials-local"]):
            r = subprocess.run([CODEX, "plugin", *cmd], env=self.env, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=90)
            assert r.returncode == 0, r.stderr
        self.plugin = next((self.codex / "plugins/cache/essentials-local/essentials").iterdir())
        self.skill = lambda rel: (self.plugin / "skills" / rel).as_posix()
        if not Pc.first:
            self.memory("new", "Demo")
        self.demo = self.home / "Projects" / "demo"
        for file, old, new in faults:
            p = self.plugin / file
            if old is None:
                p.unlink()
                continue
            text = p.read_text(encoding="utf-8")
            assert old in text, f"the planted fault no longer fits {file}: {old}"
            p.write_text(text.replace(old, new), encoding="utf-8")

    @property
    def data(self):
        """Codex names this folder with a code when the first hook runs."""
        return next((p for p in (self.codex / "plugins/data").glob("agent-plugins/*")), self.codex / "plugins/data/none")

    def memory(self, *words):
        r = subprocess.run([sys.executable, "-I", self.skill("memory-engine/scripts/memory.py"), *words], env=self.env, cwd=self.work, capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stdout + r.stderr
        return r.stdout

    def close(self):
        wipe(self.root)


def pretend(port):
    """What makes Codex talk to the pretend GPT."""
    provider = f'model_providers.fake={{name="fake",base_url="http://127.0.0.1:{port}/v1",env_key="FAKE_KEY",wire_api="responses",request_max_retries=0,stream_max_retries=0}}'
    return ["-c", 'model_provider="fake"', "-c", provider, "-c", 'model="gpt-6.3-astra"', "--disable", "enable_request_compression",
            "--skip-git-repo-check", "--dangerously-bypass-hook-trust", "--dangerously-bypass-approvals-and-sandbox", "--json"]


class Chat:
    def __init__(self, pc):
        self.pc, self.id = pc, None

    def say(self, prompt, *replies, more=()):
        """The person sends this, GPT answers with these. Gives back everything Codex sent to GPT, and what Codex printed."""
        fake = Fake(replies)
        cmd = [CODEX, "exec", *(["resume", self.id] if self.id else []), *pretend(fake.port), *more, prompt]
        r = subprocess.run(cmd, env=self.pc.env, cwd=self.pc.work, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=170)
        fake.close()
        self.out = r.stdout + r.stderr
        found = re.search(r'"thread_id":"([\w-]+)"', r.stdout)
        self.id = self.id or (found and found[1])
        self.asked, self.requests = len(fake.requests), fake.requests
        self.last = json.dumps(fake.requests[-1]["input"], ensure_ascii=False) if fake.requests else ""
        self.first = json.dumps(fake.requests[0]["input"], ensure_ascii=False) if fake.requests else ""
        return self

    def record(self):
        first, _, last = self.id.rpartition("-")
        return self.pc.data / "projects/codex" / f"{last}-{first}.jsonl"


def run(command):
    return {"call": "exec", "input": f"const r = await tools.exec_command({{cmd:{json.dumps(command)}}}); text(r.output);"}


def patch(path, text="hello"):
    body = f"*** Begin Patch\n*** Add File: {Path(path).as_posix()}\n+{text}\n*** End Patch"
    return {"call": "exec", "input": f"try {{ const r = await tools.apply_patch({json.dumps(body)}); text(JSON.stringify(r)); }} catch (e) {{ text(String(e)); }}"}


def opens(pc, name):
    return run(f"Get-Content -Raw '{pc.skill(name + '/SKILL.md')}'")


def say(text, size=5000):
    return {"say": text, "size": size}


# ---------- the tests: each gives a list of (what must hold, whether it does) ----------

def t_start(pc):
    """At the start GPT learns when to open which skill, and director stays with the person."""
    c = Chat(pc).say("hello there", say("Hi."))
    return [("the wake-up line arrives", "The essentials pack is installed" in c.first), ("internalize's moments arrive", "- internalize: Takes in what the person hands over" in c.first),
            ("director isn't offered to GPT", "essentials:director" not in c.first and "- director:" not in c.first)]


def t_names(pc):
    """A skill opens by its long name, also director; for the short name a script tells GPT which page to read."""
    long = Chat(pc).say("$essentials:director finish it", say("ok\n\nDirector: finished")).last
    short = Chat(pc).say("$x1 the checklist costs $50", say("ok")).last
    return [("the long name opens it, also director", "Director is now on" in long), ("the short name points to its page", "skills/x1/SKILL.md now and work by it" in short)]


def t_command(pc):
    """An instruction is saved word for word at once, and GPT can't finish before it is sorted; twice at most."""
    order = "Please always make the titles blue, never green. And keep the old photo on the first page."
    c = Chat(pc).say("$essentials:memory-engine start demo", run(f"python -I '{pc.skill('memory-engine/scripts/memory.py')}' start demo"), say("Here it is."))
    c.say(order, say("Done."), say("Done again."), say("Done, really."))
    log = pc.demo / "commands.md"
    return [("saved word for word", log.is_file() and order in log.read_text(encoding="utf-8")),
            ("sent back exactly twice", c.asked == 3), ("told what is missing", "commands.md came from the person and isn't sorted" in c.last)]


def t_handed(pc):
    """A repo is saved whole before any work, and stops the first edit until internalize is open or it is only a question."""
    said = "Here is a repo I want to use: https://github.com/someone/great-thing and it has good tests."
    c = Chat(pc).say(said, patch(pc.work / "a.txt"), patch(pc.work / "a.txt"), say("Done."))
    saved = list((pc.home / "Projects/_handed-over").glob("*.md"))
    return [("saved whole", len(saved) == 1 and said in saved[0].read_text(encoding="utf-8")), ("GPT is told to open internalize", "open the internalize skill before any other work" in c.first),
            ("the first edit is refused", "internalize isn't open" in c.last), ("the second goes through", (pc.work / "a.txt").is_file())]


def t_guides(pc):
    """A skill page can't be changed before both writing guides are open."""
    page = pc.home / ".claude/skills/new-skill/SKILL.md"
    c = Chat(pc).say("Change my skill", patch(page, "too early"), say("ok"))
    early = page.exists()
    c.say("Go on", run(f"python -I '{pc.skill('coordinator2/scripts/guide.py')}' both"), patch(page, "by the guides"), say("ok"))
    return [("refused without the guides", not early), ("goes through with them", page.is_file() and "by the guides" in page.read_text())]


def t_shell(pc):
    """The same through a command, which only shows afterwards: GPT is sent back before it may finish."""
    page = pc.home / ".claude/skills/old-skill/SKILL.md"
    c = Chat(pc).say("Change my skill", run(f"Set-Content '{page.as_posix()}' 'changed by a command'"), say("Done."), say("Done."), say("Done."))
    return [("sent back", "was changed without its guides" in c.last), ("twice at most", c.asked == 4)]


def t_opened(pc):
    """Opening memory-engine brings coordinator's page and the projects, without another step."""
    c = Chat(pc).say("Let's go on with my project", opens(pc, "memory-engine"), say("ok"))
    return [("coordinator's page arrives", "Offer it once" in c.last and "coordinator and token-optimization are always on" in c.last), ("token-optimization's page arrives whole", LAST_LINE in c.last), ("the projects arrive", "- demo (" in c.last), ("rebuilding stays off", "load prompt-engineer too" not in c.last)]


def t_lost(pc):
    """With its script gone, the message still reaches GPT."""
    c = Chat(pc).say("Are you there?", say("Yes."))
    return [("the message arrives", c.asked == 1 and "Are you there?" in c.last)]


def t_broken(pc):
    """With a rule script that can't run, the message still reaches GPT, and the next start says so."""
    c = Chat(pc).say("Are you there?", say("Yes."))
    seen = pc.data / "last-error.txt"
    return [("the message arrives", c.asked == 1 and "Are you there?" in c.last), ("the fault is remembered", seen.is_file() and "SyntaxError" in seen.read_text(encoding="utf-8"))]


def t_rebuild(pc):
    """Rebuilding messages is off, and on from $prompt-engineer until "stop rewriting"."""
    long = "I was thinking about the garden plan. It could have more shade near the house. The trees are too small there."
    c = Chat(pc).say(long, say("Fine."))
    off = c.asked
    c.say("$essentials:prompt-engineer " + long, say("Fine."), say("Fine."), say("Fine."))
    on = c.asked
    c.say("stop rewriting", say("ok"))
    c.say(long, say("Fine."))
    return [("off at first", off == 1), ("on after $prompt-engineer", on == 3), ("off again", c.asked == 1)]


def t_director(pc):
    """Director keeps GPT going, six replies at most, and lets go at the line that says so."""
    c = Chat(pc).say("$essentials:director finish the list", *[say(f"Part {i}.") for i in range(12)])
    many = c.asked
    d = Chat(pc).say("$essentials:director finish the list", say("Part one."), say("All of it is done.\n\nDirector: finished"), say("too much"))
    d2 = d.asked
    d.say("thanks", say("You're welcome."), say("too much"))
    return [("sent on with its questions", "Director's check" in c.last), ("at most six replies", many == 7), ("lets go at the line", d2 == 2), ("and stays off", d.asked == 1)]


def t_two_chats(pc):
    """A file another chat just changed can't be changed without looking first."""
    Chat(pc).say("Write it", patch(pc.work / "shared.txt", "one"), say("ok"))
    (pc.work / "shared.txt").unlink()
    c = Chat(pc).say("Write it too", patch(pc.work / "shared.txt", "two"), say("ok"))
    return [("refused", "Another chat (record" in c.last and not (pc.work / "shared.txt").exists())]


def t_big(pc):
    """In a big chat a new part is stopped once, so that GPT decides; reading isn't."""
    c = Chat(pc).say("First part", say("Done.", 150_000))
    c.say("Now write something new", run("Get-Date"), patch(pc.work / "new.txt"), say("ok", 150_000))
    return [("the note arrives", "Handoff moment: this chat is at 150k tokens. OPEN" in c.first), ("reading isn't stopped", "where a new part costs less" not in c.last.split("custom_tool_call_output")[1 if c.last.count("custom_tool_call_output") else 0]),
            ("the first edit is", "where a new part costs less in a new chat" in c.last and not (pc.work / "new.txt").exists())]


def t_break(pc):
    """After a long break in a big chat the message isn't lost: it waits in a handoff, and goes through when sent again."""
    c = Chat(pc).say("First part", say("Done.", 150_000))
    p = c.record()
    p.write_text(re.sub(r'"timestamp":"20\d\d', '"timestamp":"2020', p.read_text(encoding="utf-8")), encoding="utf-8")
    c.say("And now the second part", say("ok"))
    stopped, made = c.asked == 0, list((pc.data / "handoffs").glob("*.md"))
    kept = made and "And now the second part" in made[0].read_text(encoding="utf-8")
    c.say("And now the second part", say("ok"))
    return [("stopped before it costs anything", stopped), ("the message is in the handoff", bool(kept)), ("sent again, it goes through", c.asked == 1)]


def t_unsaved(pc):
    """GPT can't stop with a project's memory unsaved."""
    c = Chat(pc).say("$essentials:memory-engine start demo", run(f"Add-Content '{(pc.demo / 'notes.md').as_posix()}' 'a new thing'"), say("Done."), say("Done."))
    return [("sent back once", c.asked == 3 and "The project memory is not saved yet" in c.last)]


def t_summary(pc):
    """After Codex summarizes a chat, coordinator's page comes back and the guides count as closed."""
    c = Chat(pc).say("$essentials:essentials my projects", run(f"python -I '{pc.skill('coordinator2/scripts/guide.py')}' both"), say("ok", 5000))
    c.say("Go on", say("ok", 5000), say("ok"), say("ok"), more=("-c", "model_auto_compact_token_limit=1000"))
    c.say("And on", say("ok"), say("ok"), say("ok"))
    text = c.record().read_text(encoding="utf-8")
    return [("the summary was noticed", '"compact_boundary"' in text), ("coordinator is back", "coordinator and token-optimization are always on" in c.last)]


def t_proof(pc):
    """proof can see what the person said, which picture was opened, and that a helper looked."""
    (pc.work / "shot.png").write_bytes(PNG)
    c = Chat(pc).say("The blue one looks perfect to me", {"call": "exec", "input": f"const r = await tools.view_image({{path:{json.dumps(str(pc.work / 'shot.png'))}}}); text('seen');"}, say("ok"))
    code = (f"import sys, os; os.environ['CODEX_THREAD_ID']={c.id!r}; sys.path.insert(0, {pc.skill('proof/scripts')!r}); sys.argv=['x']; import proof as p; "
            "print(p.who_said(p.CHAT, 'blue one looks perfect'), p.who_said(p.CHAT, 'never said this'), p.was_opened(p.CHAT, 'shot.png'), p.was_opened(p.CHAT, 'other.png'))")
    r = subprocess.run([sys.executable, "-I", "-c", code], env=pc.env, capture_output=True, text=True, cwd=pc.work)
    return [("found: " + (r.stdout + r.stderr).strip()[-200:], r.stdout.split() == ["person", "True", "False"] or r.stdout.strip() == "person  True False")]


def t_helper(pc):
    """What a helper does is kept apart, and the rules leave it alone."""
    c = Chat(pc).say("Use a sub-agent to look at demo", {"call": "spawn_agent", "namespace": "collaboration", "input": {"task_name": "look", "message": "Look at demo"}},
                     run("echo demo"), run("echo demo"), say("ok"), say("ok"), say("ok"))
    found = list((pc.data / "projects/codex").glob("*/subagents/*.jsonl"))
    main = c.record().read_text(encoding="utf-8")
    return [("its start is seen", '"name":"Agent"' in main), (f"its work is recorded ({len(found)} record)", bool(found)), ("it gets no notes meant for the main chat", main.count('"kind":"human"') == 1)]


def t_back(pc):
    """history.py reads this chat back, and cost.py finds its size."""
    c = Chat(pc).say("Make the roof red please", opens(pc, "x1"), say("It is red.", 60_000))
    env = {**pc.env, "CODEX_THREAD_ID": c.id}
    out = [subprocess.run([sys.executable, "-I", pc.skill(s), *a], env=env, capture_output=True, text=True, encoding="utf-8") for s, a in
           (("coordinator2/scripts/history.py", ["show", "current"]), ("handoff/scripts/cost.py", ["--work", "6", "--read", "20"]))]
    return [("the message", "Make the roof red please" in out[0].stdout), ("the skill used", "x1" in out[0].stdout), ("the size: " + (out[1].stdout + out[1].stderr).strip().replace("\n", " | ")[-260:], "This chat: 60k tokens" in out[1].stdout)]


def with_limits(reply, used=10, week=12):
    """The reply, with the plan's limits in the headers OpenAI sends them in."""
    now = int(time.time())
    return {**reply, "headers": {f"x-codex-{n}": str(v) for n, v in (("primary-used-percent", used), ("primary-window-minutes", 300), ("primary-reset-at", now + 3600),
            ("secondary-used-percent", week), ("secondary-window-minutes", 10080), ("secondary-reset-at", now + 90000))}}


def t_meter(pc):
    """The usage meter, a helper's cost and the forecast come from Codex's own records."""
    helper = {"call": "spawn_agent", "namespace": "collaboration", "input": {"task_name": "look", "message": "Look at demo", "model": "gpt-6-luna", "reasoning_effort": "high"}}
    c = Chat(pc).say("Use a sub-agent to look at demo", with_limits(helper), *[with_limits(say("ok", 100_000)) for _ in range(4)])
    env = {**pc.env, "CODEX_THREAD_ID": c.id}

    def py(*a):
        r = subprocess.run([sys.executable, "-I", *a], env=env, capture_output=True, text=True, encoding="utf-8", cwd=pc.work)
        return (r.stdout + r.stderr).strip()

    meter = py(pc.skill("agentbudget/scripts/meter.py"))
    reset = re.search(r"5-hour limit: 10% used, resets (\S+)", meter)
    budget = py(pc.skill("agentbudget/scripts/budget.py"), "--used", "10", "--resets", reset[1], "--plan", "luna@high:small*1") if reset else "no reset time"
    ahead = py(pc.skill("handoff/scripts/cost.py"), "--steps", "small, medium", "--used", "10", "--week", "12")
    models = py("-c", f"import sys; sys.path.insert(0, {pc.skill('agentbudget/scripts')!r}); import budget; print(sorted({{m for a in budget.history()[2].values() for _, m, _ in a.values()}}))")
    elsewhere = py("-c", f"import sys, datetime as d; sys.path.insert(0, {pc.skill('agentbudget/scripts')!r}); import meter; t = d.datetime.now(d.timezone.utc); meter.point_value([(t, 4.0, 'a')], {{(t, 90, t)}})")
    return [("use elsewhere gives no made-up percent: " + elsewhere[:80], elsewhere.startswith("No reading on this PC yet")),
            ("the meter: " + meter[-200:].replace("\n", " | "), bool(reset) and "Week: 12% used" in meter),
            ("the helper's turns count as a helper's, with its model: " + models[-120:], models == "['gpt-6-luna']"),
            ("agents get points: " + budget[-260:].replace("\n", " | "), "One point is about" in budget and "FITS" in budget),
            ("a forecast: " + ahead[-260:].replace("\n", " | "), "This window: steps 1-2" in ahead and "isn't known yet" in ahead)]


def t_long(pc):
    """A long page called by name arrives with its end, which Codex cuts off."""
    c = Chat(pc).say("$essentials:essentials my projects", say("ok"))
    return [("its last line arrives", "End with what was done, where it is, and the next step, in plain words." in c.first)]


def t_garbled(pc):
    """GPT is told how to read special signs, and warned when they come in garbled; a good reading gives no warning."""
    (pc.work / "a.txt").write_text("Café “Zoë” – 3 × 4", encoding="utf-8")
    # the signs as they look when garbled, written that way: newer PowerShell reads UTF-8 right by itself, as on GitHub
    (pc.work / "b.txt").write_text("Café “Zoë” – 3 × 4".encode("utf-8").decode("cp1252", "replace"), encoding="utf-8")
    bad = Chat(pc).say("read it", run("Get-Content -Raw -Encoding utf8 b.txt"), say("ok"))
    good = Chat(pc).say("read it", run("Get-Content -Raw -Encoding utf8 a.txt"), say("ok"))
    return [("told at the start", "-Encoding utf8" in bad.first), ("warned", "signs in this output are garbled" in bad.last), ("the right way reads well", "Café “Zoë” – 3 × 4" in good.last.replace('\\"', '"')),
            ("and gives no warning", "are garbled" not in good.last)]


def t_secret(pc):
    """A key or password in a message, a command or its output doesn't get into the record."""
    c = Chat(pc).say("The pass" "word: hunter2hunter is for the garden door", run("echo ghp_abcdefghijklmnopqrstuvwxyz; echo 'api_key=zyxwvu987654'"), say("ok"))
    text = c.record().read_text(encoding="utf-8")
    return [("none is kept", not re.search("hunter2|ghp_abc|zyxwvu", text)), ("the rest is", "is for the garden door" in text and text.count("[key hidden]") >= 3)]


def t_all(pc):
    """All rules at once don't get in each other's way: a small question costs one request and leaves nothing behind."""
    c = Chat(pc).say("What time is it?", run("Get-Date"), say("Noon."))
    return [("no extra request", c.asked == 2), ("nothing saved in the projects", sorted(p.name for p in (pc.home / "Projects").iterdir() if p.is_dir() and p.name != "_meta") == ["demo"])]


# what is taken away, so that the test must fail
FAULTS = {
    "start": ("hooks/codex.py", 'text += "\\n\\nWhat each is for.', 'text = "\\n\\nWhat.'),
    "command": ("hooks/user_prompt.py", "    if asks:\n", "    if False:\n"),
    "handed": ("hooks/user_prompt.py", "    handed = check_handed_over(prompt, sid)", "    handed = None"),
    "guides": ("hooks/rules.py", '        if len(c["guides"]) < 2:\n            return deny', '        if False:\n            return deny'),
    "shell": ("hooks/rules.py", '    if len(c["guides"]) < 2 and shell_changed(turn):', "    if False:"),
    "opened": ("hooks/codex.py", "    return garbled + [opened(e, sid, path, n, \"PostToolUse\")", "    return garbled + [{} "),
    "rebuild": ("hooks/user_prompt.py", 'TYPED = re.compile(r"[/$]', 'TYPED = re.compile(r"[%]'),
    "director": ("skills/director/limit.py", "LIMIT = 6", "LIMIT = 9"),
    "two_chats": ("hooks/rules.py", "    if had and had[0] != sid", "    if False"),
    "big": ("hooks/user_prompt.py", "PART_TOKENS = 120_000", "PART_TOKENS = 900_000"),
    "break": ("hooks/user_prompt.py", "BREAK_MINUTES = 60", "BREAK_MINUTES = 10 ** 12"),
    "unsaved": ("hooks/codex.py", '    if on.get("memory"):', "    if False:"),
    "summary": ("hooks/codex.py", 'e.get("source") == "compact"', "False"),
    "proof": ("hooks/hooks.json", "|view_image", ""),
    "helper": ("hooks/codex.py", 'if kind == "PostToolUse":', "if False:"),
    "meter": ("skills/agentbudget/scripts/meter.py", 'kind == "session_meta" and chat is None', 'kind == "session_meta"'),
    "long": ("hooks/codex.py", "CUT = 8000", "CUT = 80000"),
    "garbled": ("hooks/codex.py", "if GARBLED.search(got) else []", "if False else []"),
    "secret": ("hooks/codex.py", 'return KEYS.sub(" [key hidden]", text)', "return text"),
    "back": ("hooks/codex.py", 'b\'"token_count"\' in line', "False"),
}
ALWAYS = {"lost": [("hooks/codex.py", None, None)], "broken": [("hooks/rules.py", "import json\n", "import json (\n")]}      # these tests are the fault


def one(name, faulty):
    pc = Pc([FAULTS[name]] if faulty else ALWAYS.get(name, []))
    try:
        return name, faulty, globals()["t_" + name](pc)
    except Exception as e:
        return name, faulty, [(f"{type(e).__name__}: {e}", False)]
    finally:
        pc.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    names = [n[2:] for n in globals() if n.startswith("t_")]
    if sys.argv[1:2] == ["--part"]:
        part, parts = map(int, sys.argv[2].split("/"))
        names = names[part - 1::parts]
    else:
        names = sys.argv[1:] or names
    jobs = [(n, f) for n in names for f in (False, True) if not f or n in FAULTS]
    bad, begun = 0, time.time()
    Pc.first = Pc()
    with concurrent.futures.ThreadPoolExecutor(min(14, max(2, (os.cpu_count() or 4) - 2))) as pool:
        for name, faulty, held in pool.map(lambda j: one(*j), jobs):
            good = all(ok for _, ok in held)
            fine = good != faulty
            bad += not fine
            print(f"{'ok  ' if fine else 'FAIL'} {name}{' without its check: the test ' + ('fails, as it should' if fine else 'does not notice') if faulty else ''}")
            if not faulty:
                for what, ok in held:
                    print(f"       {'yes' if ok else 'NO '} {what}")
    Pc.first.close()
    print(f"{len(jobs) - bad} of {len(jobs)} as expected, {time.time() - begun:.0f} s")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
