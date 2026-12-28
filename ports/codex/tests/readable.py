#!/usr/bin/env python3
"""Does what Claude wrote reach GPT whole and readable, through the real Codex?   python -I readable.py

1. Every page of the pack, read the way GPT is told to read a file here, compared letter by letter with what Codex then sends to GPT.
2. Every skill the person can call by name, compared the same way.
3. A project made and filled by Claude's own memory-engine, opened by GPT with the one in this port, and the other way round.
Free: a pretend GPT, a throwaway home folder, no internet.
"""
import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402

CLAUDE = next(p for p in (Path(__file__).resolve().parents[3], Path.home() / ".claude/essentials-plugin/essentials") if (p / "skills/memory-engine").is_dir()) / "skills/memory-engine/scripts/memory.py"
flat = lambda t: "\n".join(line.rstrip() for line in t.replace("\r\n", "\n").strip().split("\n"))


def received(request):
    """All text in one request, as GPT gets it."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
        elif isinstance(x, str):
            out.append(x)
    walk(request["input"])
    return flat("\n".join(out))


def ask(pc, prompt, *replies):
    chat = R.Chat(pc).say(prompt, *replies)
    return chat, received(chat.requests[-1])


def compare(name, text, got):
    if flat(text) in got:
        return None
    missing = [line for line in flat(text).split("\n") if line.strip() and line not in got]
    if not missing:         # a long page comes in two parts
        return None
    return f"{name}: {len(missing)} lines don't arrive as written, first: {missing[0][:110] if missing else 'the order'}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R.Pc.first = pc = R.Pc()
    skills = pc.plugin / "skills"
    pages = sorted(skills.rglob("*.md"))
    named = [p for p in pages if p.name == "SKILL.md"]

    def read(some):
        """Several pages in one chat, one command each. The last request holds them all."""
        own = R.Pc()
        try:
            _, got = ask(own, "read them", *[R.run(f"Get-Content -Raw -Encoding utf8 '{own.skill(p.relative_to(skills).as_posix())}'") for p in some], R.say("ok"))
            return [compare("read " + p.relative_to(skills).as_posix(), p.read_text(encoding="utf-8"), got) for p in some]
        finally:
            own.close()

    def called(page):
        own = R.Pc()
        try:
            _, got = ask(own, f"$essentials:{page.parent.name} go", R.say("ok\n\nDirector: finished"))
            return [compare("called " + page.parent.name, page.read_text(encoding="utf-8").split("---\n", 2)[2], got)]
        finally:
            own.close()

    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        jobs = [pool.submit(read, pages[i::10]) for i in range(10)] + [pool.submit(called, p) for p in named]
        bad = [b for job in jobs for b in job.result()]
    words = "Café “Zoë” – the roof is 3 × 4 m → red, not green"
    claude = lambda *a: subprocess.run([sys.executable, "-I", str(CLAUDE), *a], env=pc.env, cwd=pc.work, capture_output=True, text=True, encoding="utf-8").stdout
    claude("new", "Summer house")
    claude("request", "summer-house", "roof", words, words)
    _, got = ask(pc, "go on", R.run(f"python -I '{pc.skill('memory-engine/scripts/memory.py')}' requests summer-house"), R.say("ok"))
    bad.append(None if words in got else "a wish Claude saved doesn't reach GPT as written")
    ask(pc, "go on", R.run(f"python -I '{pc.skill('memory-engine/scripts/memory.py')}' request summer-house door 'GPT: {words}' '{words}'"), R.say("ok"))
    bad.append(None if "GPT: " + words in claude("requests", "summer-house") else "a wish GPT saved doesn't reach Claude as written")
    pc.close()
    wrong = [b for b in bad if b]
    print(f"{len(bad) - len(wrong)} of {len(bad)} arrive exactly as written ({len(pages)} pages read, {len(bad) - len(pages) - 2} skills called, 2 ways between Claude's and GPT's memory)")
    print("\n".join("  " + w for w in wrong))
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
