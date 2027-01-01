#!/usr/bin/env python3
"""Cobra's short look at a rule: will it be remembered, does it sit in the right place, and is it worded for the model that reads it?

    python -I certify.py FILE "words of the rule" --for claude|gpt|any [--always "why every chat has to read it"] [--test NAME]

It answers what a file can answer, so it costs one command and no second chat: whether the words are there, what opens that file
and when, how many tokens it takes there, and whether the rule names a model it isn't meant for. coordinator2 runs it when a lasting
rule was written. Whether the wording is good stays with prompt-engineer, whose page has to be open for it. Work that people
look at still gets cobra's whole look.

A rule inside a script is only kept when the script works, so it also needs --test: the name of the test that shows it, which is run
here. Whether that test really tests this rule is for a reader to judge, so the answer names it.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

CLAUDE = re.compile(r"\b(?:claude|opus|sonnet|haiku|AskUserQuestion)\b", re.I)
GPT = re.compile(r"\b(?:gpt(?:-[\w.]+)?|codex|openai|AGENTS\.md)\b", re.I)
ALWAYS_OPEN = (*config.OPENED_BY_SCRIPT, *config.OPENED_BY_CLAUDE)


def flat(text):
    return " ".join(text.split())


def paragraph(text, words):
    """The line or paragraph that holds the words, which is what the rule costs to read."""
    return next((flat(p) for p in [*text.splitlines(), *re.split(r"\n\s*\n", text)] if flat(words) in flat(p)), flat(words))


def linked(path):
    """Does another page or script of the pack name this page? A page nobody names is never opened."""
    root = path.parent
    while root.name != "skills" and root != root.parent:
        root = root.parent
    if root.name != "skills":
        return False
    spots = [p for p in [*root.glob("*/**/*.md"), *root.glob("*/**/*.py"), *root.parent.glob("hooks/*.py")] if p != path]
    return any(path.name in p.read_text(encoding="utf-8", errors="ignore") for p in spots)


def opens(path):
    """(when Claude gets this file, "chat" when every chat reads it, else "work", "step" or "script"). None when nothing opens it."""
    import workers
    parts, name = path.parts, path.name
    if path.parent == workers.folder().resolve() or name == "checklist.md" and path.parent.name == "references":
        worker = path.parent.parent.name if name == "checklist.md" else path.stem
        if worker == "everyone":
            return "with the first message of every chat, and answered before the end", "chat"
        return f"each time {worker} opens, and it is answered before the end", "work"
    if path.parent.name == "hooks" and path.suffix in (".py", ".json"):
        return "by a script, every time", "script"
    if name in ("CLAUDE.md", "AGENTS.md"):
        return "in every chat", "chat"
    if path.parent.name.endswith(("_taste", "-taste")):
        return ("with every piece of work", "chat") if path.stem == "always" else (f"with work of the kind {path.stem}", "work")
    if "skills" in parts and name == "SKILL.md":
        skill = path.parent.name
        return f"when {skill} opens" + (", which is at the start of real work" if skill in ALWAYS_OPEN else ""), "work"
    if "skills" in parts and linked(path):
        return f"when {parts[parts.index('skills') + 1]} reaches the step that names it", "step"
    if name in ("CONTEXT.md", "MEMORY.md", "commands.md", "lessons.md") or "threads" in parts or "memory" in parts:
        return "when its project opens", "work"
    return None


def tested(name):
    """Why this test doesn't show the rule: it isn't there, or it fails. Empty when it passed."""
    folder = config.HOOKS.parent / "tests"
    if not name:
        return "a rule in a script needs the test that shows it: --test NAME"
    if not re.fullmatch(r"test_\w+", name) or not any(re.search(rf"def {name}\(", p.read_text(encoding="utf-8")) for p in folder.glob("test_*.py")):
        return f"there is no test called {name}"
    ran = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(folder), "-k", f"*.{name}"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=folder.parent, timeout=100)
    return "" if ran.returncode == 0 and re.search(r"^Ran [1-9]", ran.stderr, re.M) else f"its test {name} doesn't pass"


def look(file, words, reader="any", always="", test=""):
    """(problems, the line that says what was found)."""
    path = Path(file).expanduser().resolve()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [f"{file} can't be read, so nothing will remember this rule"], ""
    if not flat(words) or flat(words) not in flat(text):
        return [f"{path.name} doesn't hold those words"], ""
    where, rule = opens(path), paragraph(text, words)
    cost = max(1, len(rule) // 4)
    problems = []
    if not where:
        problems.append(f"nothing opens {path.name}, so the rule would be forgotten. Put it where the work happens, or name this page there")
    elif where[1] == "chat" and not always.strip():
        problems.append("every chat would read this. Move it to the worker or the step that needs it, or give --always \"why every chat needs it\"")
    if where and where[1] != "script":
        if reader != "claude" and config.CLAUDE_ONLY.search(rule) or reader != "gpt" and config.CODEX_ONLY.search(rule):
            problems.append(f"it uses something that only {'Claude Code' if config.CLAUDE_ONLY.search(rule) else 'Codex'} has. Mark it for that model, and give the other one its counterpart")
        rule = re.sub(r"`[^`]*`", "", rule)         # a command or a file name in it isn't the wording
        if reader == "any" and (CLAUDE.search(rule) or GPT.search(rule)):
            problems.append("it is meant for any model, but its words name one. Say it without, or mark it for that model")
        if reader == "gpt" and path.name == "SKILL.md":
            problems.append("it is for GPT, but Claude reads this page each time. Put it on the page for GPT")
        if reader == "claude" and GPT.search(rule) and not CLAUDE.search(rule):
            problems.append("it is for Claude, but its words are about GPT")
    listed = next((r for r in __import__("workers").read(path) if flat(words) in flat(r["rule"])), None)
    if listed and listed["model"] != reader:
        problems.append(f"it stands under the rules for {listed['model']}, but it is for {reader}")
    if where and where[1] == "script":
        if len(flat(words).split()) < 4:
            problems.append("that isn't a rule. Give the line of the script that says what it keeps")
        why = tested(test)
        if why:
            problems.append(why)
        return problems, f"{path.name}, for {reader}: it runs {where[0]}, and costs no tokens until it speaks. {test} passed and has to show this rule."
    return problems, f"{path.name}, for {reader}: read {where[0]}; about {cost} tokens then, none elsewhere." if where else ""


def main(argv):
    given = {}
    for name in ("--for", "--always", "--test"):
        if name in argv:
            i = argv.index(name)
            given[name], argv = " ".join(argv[i + 1:i + 2]), argv[:i] + argv[i + 2:]
    if len(argv) != 2 or given.get("--for") not in ("claude", "gpt", "any"):
        sys.exit(__doc__)
    problems, found = look(*argv, given["--for"], given.get("--always", ""), given.get("--test", ""))
    if problems:
        sys.exit("NOT CERTIFIED: " + "; ".join(problems) + ".")
    import workers
    workers.certified(Path(argv[0]).expanduser().resolve(), argv[1])
    print("COBRA CERTIFIED. " + found + " Say so to the person.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
