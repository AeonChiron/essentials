#!/usr/bin/env python3
"""Run a noisy command. The whole output stays on disk; the chat gets the failures, the end and the exit code.

    quiet.py -- npm test                      a command and its words
    quiet.py "cd app && npm run build"        a line for the shell
    quiet.py --keep "WARN|deprecated" -- ...  also show lines like these

Output under 4,000 characters, and every git diff or git show, comes through untouched.
When something is left out, it says how much and where the full copy is. The exit code is the command's own.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SMALL = 4_000        # characters: below this, cutting saves nothing worth having
ROOM = 12_000        # characters of failures; about what one more step costs in a chat of 150k tokens
BEFORE, AFTER = 2, 8  # lines around a failure
END = 12             # last lines, where most tools put their summary
KEEP_DAYS = 3

FAIL = re.compile(r"error|fail(?!(?:ed|ures?|s)?[:=\s]+0\b)|exception|traceback|panic|fatal|assert|not ok\b|✗|✘|✕|×|unhandled|segmentation|"
                  r"undefined reference|cannot |denied|not found|timed? ?out|aborted", re.I)
CLEAN = re.compile(r"\b(?:0|no) (?:errors?|failed|failures?|warnings?)\b", re.I)
PASSED = re.compile(r"^\s*(?:✓|✔|√|ok\b|PASS\b)|\b(?:PASSED|\.\.\. ok)\s*(?:\[\s*\d+%\])?\s*$")
WHOLE = re.compile(r"\bgit\b(?:\s+-{1,2}\S+(?:\s+(?!diff\b|show\b)\S+)?)*\s+(?:diff|show)\b|^\s*diff\b")
ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*\x07|.)")


def shell():
    """Git Bash on Windows, never the bash of WSL that System32 offers first."""
    for p in (os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"), os.environ.get("SHELL"), r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if p and os.path.isfile(p) and "system32" not in p.lower():
            return p
    sys.exit("quiet.py: no shell found; give the command as separate words after --")


def run(words, path):
    if len(words) == 1 and re.search(r"[\s|&;<>$]", words[0]) and not os.path.isfile(words[0]):
        words = [shell(), "-c", words[0]]
    else:
        words = [shutil.which(words[0]) or words[0], *words[1:]]
    with open(path, "wb") as f:
        try:
            return subprocess.run(words, stdout=f, stderr=subprocess.STDOUT).returncode
        except OSError as e:
            f.write(f"quiet.py: could not start {words[0]}: {e}\n".encode())
            return 127


def pick(lines, extra):
    """The numbers of the lines worth showing: failures with what surrounds them, then the end."""
    hits = set()
    for i, line in enumerate(lines):
        failing = FAIL.search(CLEAN.sub("", line)) and not PASSED.search(line)
        if failing or (extra and extra.search(line)):
            hits.add(i)
    around = set()
    for i in hits:
        for j in range(i - BEFORE, i + AFTER + 1):
            if 0 <= j < len(lines) and (j in hits or not PASSED.search(lines[j])):
                around.add(j)
    return hits, around, set(range(max(0, len(lines) - END), len(lines)))


def fit(lines, hits, around, end):
    """Fill the room: the end first, then failures, then their surroundings."""
    show, used = set(), 0
    for group in (sorted(end), sorted(hits | around)):
        for i in group:
            if i in show:
                continue
            size = min(len(lines[i]), 600) + 1
            if used + size > ROOM:
                continue
            show.add(i)
            used += size
    return show


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--keep", help="also show lines that match this pattern")
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    words = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not words:
        p.error("no command given")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    extra = re.compile(a.keep) if a.keep else None

    folder = Path(tempfile.gettempdir()) / "token-optimization"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.log"):
        if time.time() - old.stat().st_mtime > KEEP_DAYS * 86400:
            old.unlink(missing_ok=True)
    path = folder / f"{time.strftime('%m%d-%H%M%S')}-{os.getpid()}.log"

    start = time.time()
    code = run(words, path)
    data = path.read_bytes()
    raw = data.decode("utf-8", "replace").replace("\r\n", "\n")
    if len(raw) <= SMALL or WHOLE.search(" ".join(words)):
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        if code:
            print(f"[exit code {code}]")
        else:
            path.unlink(missing_ok=True)
        return code

    # a progress bar redraws one line many times: only its last state counts
    lines = [ANSI.sub("", x.rstrip("\r").rsplit("\r", 1)[-1]) for x in raw.rstrip("\n").split("\n")]
    hits, around, end = pick(lines, extra)
    show = fit(lines, hits, around, end)
    print(f"[exit code {code}] {len(lines):,} lines in {time.time() - start:.0f}s. Full output: {path}")
    last = -1
    for i in sorted(show):
        if i > last + 1:
            print(f"  ... {i - last - 1:,} lines")
        text = lines[i]
        print(text if len(text) <= 600 else f"{text[:600]} [+{len(text) - 600:,} characters]")
        last = i
    missing = len(hits - show)
    if missing:
        print(f"[{missing:,} more lines with an error word are not shown: search the full output]")
    elif code and not hits:
        print("[it failed without any known error word: read the full output]")
    return code


if __name__ == "__main__":
    sys.exit(main())
