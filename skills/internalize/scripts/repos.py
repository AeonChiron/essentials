#!/usr/bin/env python3
"""Download GitHub repos side by side and print the facts a card needs. Runs none of their code.

    python -I repos.py FOLDER owner/name [owner/name ...]      (a full GitHub address works too)
"""
import collections
import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BIG = 150_000     # KB. Past this only the file names come down, and a file when it is opened
DESIGN = re.compile(r"(^|/)(architecture|design|how[-_]it[-_]works|overview|internals|concepts?|spec)[^/]*\.(md|mdx|rst)$", re.I)
SETUP = r"\.claude/|CLAUDE\.md|claude_desktop_config|mcp add|\.codex/"
sys.stdout.reconfigure(encoding="utf-8")


def git(*args, cwd=None, wait=60):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
    r = subprocess.run(["git", "-c", "core.longpaths=true", *args], cwd=cwd, env=env, timeout=wait,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def facts(folder, name):
    out = [f"## {name}"]
    info = {}
    try:
        ask = urllib.request.Request(f"https://api.github.com/repos/{name}", headers={"User-Agent": "repo-facts"})
        info = json.load(urllib.request.urlopen(ask, timeout=20))
        out.append(f"{info.get('description')}\nstars {info['stargazers_count']} · last change {info['pushed_at'][:10]} · started "
                   f"{info['created_at'][:10]}{' · ARCHIVED' if info['archived'] else ''}{' · a fork' if info['fork'] else ''}")
    except Exception as e:
        out.append(f"GitHub's facts could not be read ({e}); the rest comes from the download")
    big = info.get("size", 0) > BIG
    place = folder / name.replace("/", "__")
    if not place.exists():
        code, _, err = git("clone", "-q", "--depth", "1", *(["--filter=blob:none", "--sparse"] if big else []),
                           f"https://github.com/{name}", str(place), wait=150)
        if code:
            return "\n".join(out + [f"FAIL: not downloaded: {err[:300]}"])
    files = [f for f in git("ls-tree", "-r", "--name-only", "HEAD", cwd=place)[1].split("\n") if f]
    out.append(f"version {git('log', '-1', '--format=%h, %cs', cwd=place)[1]} · {len(files)} files · {place.as_posix()}")
    if big:
        out.append("very large: only names were downloaded. `git show HEAD:path` opens one file, `git sparse-checkout add folder` one folder")
    texts = [f for f in files if re.match(r"(licen[cs]e|copying|notice)", f, re.I)]
    out.append(f"licence {(info.get('license') or {}).get('spdx_id') or 'not named by GitHub'}; files: {', '.join(texts[:5]) or 'NONE, so nothing may be copied'}")
    top = collections.Counter(f.split("/")[0] + "/" for f in files if "/" in f)
    out.append("main folders: " + ", ".join(f"{k} {v}" for k, v in top.most_common(10)))
    kinds = collections.Counter(Path(f).suffix for f in files if Path(f).suffix)
    out.append("file types: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common(6)))
    pages = sorted((f for f in files if DESIGN.search(f) and not re.search(r"translat|/(zh|ja|ko|de|fr|es)[-/]", f)), key=lambda f: (f.count("/"), f))
    out.append("design pages: " + (", ".join(pages[:8]) or "none found; start with the README"))
    if not big:
        hits = git("grep", "-lIE", SETUP, "--", ".", ":!*test*", ":!*.lock", ":!.agents", ":!.claude", ":!.github", cwd=place)[1].split("\n")
        hits = [h for h in hits if h and not re.search(r"translat|changelog|website/", h, re.I)]
        hits.sort(key=lambda h: not re.search(r"install|setup|hook|client", h, re.I))   # what an install changes comes first
        out.append(f"files that name Claude's own setup: {len(hits)}" + (f", such as {', '.join(hits[:8])}" if hits else ""))
    return "\n".join(out)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    names = []
    for a in sys.argv[2:]:
        m = re.fullmatch(r"(?:https?://github\.com/)?([\w.-]+/[\w.-]+?)(?:\.git)?(?:/.*)?/?", a)
        if not m:
            sys.exit(f"not a repo: {a} (use owner/name; for an organization, choose one of its repos first)")
        names.append(m[1])

    def safe(name):
        try:
            return facts(folder, name)
        except Exception as e:
            return f"## {name}\nFAIL: {e}"
    with ThreadPoolExecutor(4) as pool:
        reports = list(pool.map(safe, dict.fromkeys(names)))
    print("\n\n".join(reports))
    sys.exit(any("FAIL:" in r for r in reports))


if __name__ == "__main__":
    main()
