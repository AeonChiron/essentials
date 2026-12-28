#!/usr/bin/env python3
"""Build essentials for Codex from Claude's plugin.

    python -I port.py [folder of Claude's essentials]        writes dist/ beside this file, and differences.md
    python -I port.py --check                                on GitHub: fails when what stands there isn't what the build gives

Claude's version is the only source. Everything that differs is in swaps.py; codex/ holds the two small files that let
the pack's own rule scripts run on Codex's events. The build stops when an original changed under a swap, when something
only Claude Code understands is left, or when a link is dead.
"""
import difflib
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from swaps import BY_HAND, CHECK, F, FACTS, LEFT_OUT, NOTE, SHOWN, SWAPS  # noqa: E402

REPO = HERE.parents[1] if (HERE.parents[1] / ".claude-plugin" / "plugin.json").is_file() else None      # on GitHub this folder is ports/codex
CHECK_ONLY = "--check" in sys.argv
GIVEN = [a for a in sys.argv[1:] if a != "--check"]
SOURCE = Path(GIVEN[0]) if GIVEN else REPO or Path.home() / ".claude" / "essentials-plugin" / "essentials"
DIST = HERE / "raw" / "dist"      # "raw": the project check skips that name, and the templates in here have links that only work in a new project
OUT = DIST / "plugins" / "essentials"
PARTS = (".agents", "plugins/essentials")      # where Codex looks when it installs from GitHub
LEFT = re.compile(r"\bClaude\b|\bOpus\b|\bSonnet\b|\bHaiku\b|CLAUDE_|\$ARGUMENTS|^!`|\bSkill tool\b|ListAgents|AskUserQuestion|(?:start|detach|get|move)_sessions?\b|"
                  r"_sections?\b|set_session_title|SavePlugin|ListPlugins|notify_when_idle|(?<![\w.~/])/(?:essentials|director|handoff|prompt-engineer)\b", re.M)
FINE = re.compile(r"~/\.claude/|for Claude\b|Build Claude's plugin|Claude's own (?:copy|setup)|Claude's or Codex's|in Codex or in Claude|and Codex both|GPT, Claude or|"
                  r"Claude works on the same|called Claude is|measured in Claude|\*\*Claude Opus 5\.6:\*\*|GPT-6\.3 or Opus 5\.6|fit-for-opus|saved from Claude|\"Written by Claude")
KEPT = ("Its hooks check the pack's rules while you work. For that they keep a record of each chat (your messages, commands and changes, without keys or passwords) "
        "in the plugin's data folder on this computer. Nothing is sent anywhere. Delete that folder to remove it, or switch the hooks off in Settings > Hooks.")
FRONT = 200      # our own limit: OpenAI and Anthropic only say to put the main use first, because long lists get cut at the end
FIELDS = re.compile(r"^(?:argument-hint|allowed-tools|disable-model-invocation|hooks):.*\n(?:[ \t]+.*\n|- .*\n)*", re.M)


def every(root, kind):
    """In the same order on Windows and Linux."""
    return sorted(root.rglob(kind), key=lambda p: p.as_posix().lower())


def swap(text, pairs, where):
    for old, new in pairs:
        if old not in text:
            sys.exit(f"fail: {where} no longer says: {old[:110]!r}. Look what changed there, then bring swaps.py up to date.")
        text = text.replace(old, new)
    return text


def page(text, name, main):
    """What is the same on every page: the header, the person's request, and the folder of the skill."""
    if main:
        _, head, body = text.split("---\n", 2)
        head = re.sub(r"\bUse on /([\w-]+)", r"Use on $essentials:\1", FIELDS.sub("", head))
        body = re.sub(r"^(.+): \$ARGUMENTS$", rf"\1: what the person wrote with `$essentials:{name}`, or else their last message.", body, flags=re.M)
        if "${CLAUDE_SKILL_DIR}" in body:
            title, rest = re.match(r"(\s*# .+\n\n)([\s\S]*)", body).groups()
            body = title + NOTE + rest
        text = f"---\n{head}---\n{body}"
    return text


def build():
    asdata = lambda d: json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    if DIST.exists():
        if not (DIST / ".agents" / "plugins" / "marketplace.json").is_file():
            sys.exit(f"fail: {DIST} was not made by this script")
        shutil.rmtree(DIST)
    # first, because the check above knows a folder of ours by this file, also after a build that stopped halfway
    (DIST / ".agents" / "plugins").mkdir(parents=True)
    (DIST / ".agents" / "plugins" / "marketplace.json").write_text(asdata({
        "name": "essentials-local", "interface": {"displayName": "Essentials (this PC)"},
        "plugins": [{"name": "essentials", "source": {"source": "local", "path": "./plugins/essentials"},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, "category": "Productivity"}]}), encoding="utf-8", newline="\n")
    known = json.loads((SOURCE / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    names = sorted(p.name for p in (SOURCE / "skills").iterdir() if p.is_dir())
    if names != sorted(SHOWN):
        sys.exit(f"fail: the skills are no longer the same: {sorted(set(names) ^ set(SHOWN))}. Bring SHOWN in swaps.py up to date.")
    put = lambda rel, text: ((OUT / rel).parent.mkdir(parents=True, exist_ok=True), (OUT / rel).write_text(text, encoding="utf-8", newline="\n"))

    changed, unused = {}, dict(SWAPS)
    for p in every(SOURCE, "*"):
        rel = p.relative_to(SOURCE).as_posix()
        if not p.is_file() or "__pycache__" in rel or not rel.startswith(("skills/", "hooks/")) or rel == "hooks/hooks.json" or rel in LEFT_OUT:
            continue
        old = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        if rel == "skills/director/SKILL.md":
            put("skills/director/check.md", check(old))
        new = swap(old, unused.pop(rel, []), rel)
        if rel.startswith("skills/") and rel.endswith(".md"):
            new = page(new, rel.split("/")[1], rel.endswith("/SKILL.md"))
            new = new if rel in FACTS else new.replace("${CLAUDE_SKILL_DIR}", F)      # the writing guides explain this very term
        put(rel, new)
        if new != old:
            changed[rel] = (old, new)
    if unused:
        sys.exit(f"fail: these files are gone from the original: {', '.join(unused)}")
    for name in ("codex.py", "host.py"):
        shutil.copyfile(HERE / "codex" / name, OUT / "hooks" / name)
    shutil.copyfile(HERE / "codex" / "meter.py", OUT / "skills" / "agentbudget" / "scripts" / "meter.py")
    put("hooks/hooks.json", asdata(hooks()))
    for name, line in SHOWN.items():
        by_hand = "policy:\n  allow_implicit_invocation: false\n" if name in BY_HAND else ""
        put(f"skills/{name}/agents/openai.yaml", f'interface:\n  display_name: "{name}"\n  short_description: "{line}"\n{by_hand}')
    put("plugin.json", asdata({
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "name": known["name"], "version": known["version"], "repository": "https://github.com/AeonChiron/essentials", "license": "MIT", "description": known["description"].split(" Pairs with")[0],
        "extensions": {"com.openai": {"hooks": "./hooks/hooks.json", "interface": {"displayName": "Essentials", "shortDescription": f"{len(names)} core skills working as one", "longDescription": known["description"].split(" Pairs with")[0] + " " + KEPT,
                      "developerName": "Essentials Contributors", "category": "Productivity", "capabilities": ["Read", "Write"],
                      "defaultPrompt": ["Show me my projects", "I want to use this repo in my project", "Where were we?"]}}}}))
    return names, changed


def check(page_text):
    prompt = re.search(r'^\s+prompt: (".*")$', page_text, re.M)
    return swap(json.loads(prompt[1]), CHECK, "director's check").strip() + "\n"


def hooks():
    """On Windows Codex runs the command in PowerShell. A hook that ends with code 2 blocks the message, and Python does that when the
    script is missing, so every command ends with 0 whatever happened."""
    script = "${PLUGIN_ROOT}/hooks/codex.py"
    run = lambda seconds, context=True: [{"hooks": [{
        "type": "command", "timeout": seconds, **({"additionalContextLimit": 4000} if context else {}),
        "command": f'P=$(command -v python3 || command -v python) || exit 0; "$P" -I "{script}" || exit 0',
        "commandWindows": f'if (Test-Path "{script}") {{ python -I "{script}" }}; exit 0'}]}]
    some = lambda matcher, groups: [{"matcher": matcher, **g} for g in groups]
    return {"hooks": {
        "SessionStart": run(20), "UserPromptSubmit": run(20), "Stop": run(120, False),
        "PreToolUse": some(r"^(apply_patch|\w*spawn_agent|\w*update_plan)$", run(20)),      # 0.180.0 says "collaborationspawn_agent"
        "PostToolUse": some("^(Bash|apply_patch|view_image)$", run(20))}}


def faults():
    """What would not work or not be true in Codex."""
    face = json.loads((OUT / "plugin.json").read_text(encoding="utf-8"))["extensions"]["com.openai"]["interface"]
    out = [f"plugin.json: {k} is longer than OpenAI allows" for k, most in (("displayName", 30), ("shortDescription", 30), ("longDescription", 4000)) if len(face[k]) > most]
    for p in every(OUT, "*"):
        rel = p.relative_to(OUT).as_posix()
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        if rel not in FACTS and p.suffix in (".md", ".html", ".json"):
            for n, line in enumerate(text.splitlines(), 1):
                bare = FINE.sub("", line)
                out += [f"{rel}:{n} still says {m[0]!r}: {line.strip()[:120]}" for m in LEFT.finditer(bare)][:1]
        if p.name == "SKILL.md":
            head = text.split("---\n")[1]
            if [ln.split(":")[0] for ln in head.splitlines()] != ["name", "description"] or len(head.split("description: ", 1)[1]) > 1024:
                out.append(f"{rel}: its header isn't a name and a description of at most 1,024 characters")
            says = head.split("description: ", 1)[-1]
            use = re.search(r"\bUse (?:on|at|when)", says)
            if not use or use.start() > FRONT or "Not for" not in says:
                out.append(f"{rel}: its description must say when to use it within {FRONT} characters, and what it is not for")
        if p.suffix == ".md":
            for link in re.findall(r"\]\((?!https?:|#|<)([^)#\s]+)", re.sub(r"```[\s\S]*?```|`[^`]*`", "", text)):
                if not (p.parent / link).exists() and "templates/" not in rel:
                    out.append(f"{rel}: dead link {link}")
    return out


def differences(names, changed):
    """Every changed line, so anyone can see that nothing else is different."""
    lines, same, total = ["# What differs from Claude's version", "", "Made by `port.py`. `-` is Claude's line, `+` is the one for Codex. Every other line is word for word the same.", ""], 0, 0
    for p in every(SOURCE / "skills", "*.md"):
        rel = p.relative_to(SOURCE).as_posix()
        old, new = changed.get(rel) or [p.read_text(encoding="utf-8").replace("\r\n", "\n")] * 2
        a, b = old.splitlines(), new.splitlines()
        total += len(old.split())
        same += sum(len(m.split()) for m in a) - sum(len(ln[2:].split()) for ln in difflib.ndiff(a, b) if ln.startswith("- "))
    for rel, (old, new) in changed.items():
        diff = [ln for ln in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0) if not ln.startswith(("---", "+++", "@@"))]
        lines += [f"## {rel}", "", "````diff", *diff, "````", ""]
    lines += ["## Left out", "", *(f"- `{rel}`: {why}" for rel, why in LEFT_OUT.items()), ""]
    share = same / total
    lines.insert(3, f"Of the {total:,} words in the {len(names)} skills, {share:.0%} stand in lines that are exactly the same.")
    return share, "\n".join(lines)


def drift(text):
    """Every file on GitHub that isn't what the build gives: other words, missing, or too many."""
    def files(root):
        return {p.relative_to(root).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    out = [] if (HERE / "differences.md").read_bytes().replace(b"\r\n", b"\n") == text.encode() else ["ports/codex/differences.md"]
    for part in PARTS:
        built, there = files(DIST / part), files(REPO / part)
        out += [f"{part}/{rel}" for rel in sorted({*built, *there}) if built.get(rel) != there.get(rel)]
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    names, changed = build()
    wrong = faults()
    if wrong:
        sys.exit("fail:\n  " + "\n  ".join(wrong))
    share, text = differences(names, changed)
    if CHECK_ONLY:
        if not REPO:
            sys.exit("fail: --check compares with the copy on GitHub, and this isn't one")
        if moved := drift(text):
            sys.exit("fail: these files aren't what the build gives. Run port.py and commit what it writes:\n  " + "\n  ".join(moved))
        print(f"ok: what stands here is exactly what the build gives ({len(names)} skills)")
        sys.exit()
    (HERE / "differences.md").write_text(text, encoding="utf-8", newline="\n")
    for part in PARTS if REPO else ():
        shutil.rmtree(REPO / part, ignore_errors=True)
        shutil.copytree(DIST / part, REPO / part)
    print(f"ok: {len(names)} skills, {len(changed)} files changed, {share:.0%} of the words in untouched lines, in {OUT}")
