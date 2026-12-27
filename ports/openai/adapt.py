"""Reviewed edits to executable and supporting resources, not global token substitution.

Every source file is additionally pinned by targets.json. An upstream edit
requires an explicit review of the affected mapping before building again.
"""

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"adapter anchor missing or ambiguous: {old[:100]}")
    return text.replace(old, new, 1)


def section(text, start, end, body):
    a = text.index(start)
    b = text.index(end, a + len(start))
    return text[:a] + body.rstrip() + "\n\n\n" + text[b:]


HOME = 'HOME = Path(os.environ.get("PROJECTS_HOME") or Path.home() / "Projects").resolve()'
WORKSPACE_HOME = 'HOME = Path(os.environ.get("PROJECTS_HOME") or Path.cwd() / ".essentials" / "projects").resolve()'


def adapt(path, text):
    if path == "memory-engine/scripts/memory.py":
        text = replace(text, HOME, WORKSPACE_HOME)
        text = replace(text, "Projects live in ~/Projects, or in the folder named by PROJECTS_HOME.", "Projects live under the working directory .essentials/projects, or the explicitly selected PROJECTS_HOME.")
        text = replace(text, '    write_new(HOME / "CLAUDE.md", "@AGENTS.md\\n")\n', "")
        text = replace(text, '        if (p / "CONTEXT.md").is_file():\n            return p.resolve()', '        if p.resolve().parent == HOME and (p / "CONTEXT.md").is_file():\n            return p.resolve()')
        text = section(text, "def spans(lines):", "def recheck(", '''def close():
    """No automatic transcript or Stop-hook access in the OpenAI edition."""
    print("Run check PROJECT explicitly. Automatic transcript-based close is not supported.")
    return 2''')
        text = replace(text, "runs by itself before Claude may finish", "not supported here; use check PROJECT explicitly")
        text = replace(text, "runs by itself when the skill opens", "explicitly show a relevant overview")
        return text
    if path == "essentials/scripts/project.py":
        return section(text, "PLACES = ", "ENGINE = ", '''# Only the sibling in the same installed package or skill bundle.
PLACES = [HERE.parents[1] / "memory-engine"]''')
    if path == "proof/scripts/proof.py":
        text = replace(text, HOME, WORKSPACE_HOME)
        text = section(text, 'CHATS = Path(', "LEVELS = ", '''# No private or unstable host transcript format is assumed.
CHAT = ""''')
        text = section(text, "def find(name):", "# ---------- the work:", '''def find(name):
    if not name:
        stop("Select a proof explicitly with --in NAME; run list first.")
    hit = [p for p in all_proofs() if p.name == slug(name)]
    if len(hit) != 1:
        stop("Proof name is absent or ambiguous. Use a unique proof name.")
    return hit[0]''')
        text = section(text, "# ---------- the app's own record", "# ---------- what the record adds up", '''# OpenAI hosts do not promise a stable transcript interface. Do not infer authorship.
def was_opened(chat, name):
    return None


def who_said(chat, words):
    return None''')
        text = replace(text, '    if c["how"] == "you":\n        stop(f"{cid} is for the person to judge; use ask")\n    if verdict', '    if c["how"] != "look":\n        stop(f"{cid} requires its declared check type; cannot substitute a visual assertion")\n    if verdict')
        text = replace(text, 'text=flat(seen), files=take(folder, files), ok=verdict == "pass"', 'text=flat(seen) + " (manual visual inspection; host read not independently authenticated)", files=take(folder, files), ok=verdict == "pass"')
        text = section(text, "def second(folder,", "def brief(", '''def second(folder, cid, verdict, text):
    stop("Independent reviewer provenance cannot be authenticated in this runtime; retain external review evidence separately and leave the gate unproved.")''')
        text = section(text, "def close():", "def main(", '''def close():
    print("Use finish or pause on an explicitly named proof; automatic Stop-hook proof is not supported.")
    return 2''')
        text = replace(text, "def worthless(command):\n", '''def native_argv(command):
    """Explicit JSON argv for native execution, no shell expansion."""
    if not command.lstrip().startswith("["):
        return None
    try:
        argv = json.loads(command)
    except ValueError:
        stop("invalid JSON argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(v, str) and v and "\\0" not in v for v in argv):
        stop("JSON argv must be a nonempty list of nonempty strings")
    return argv


def worthless(command):
''')
        text = replace(text, '    out = []\n    words = [re.sub(', '''    argv = native_argv(command)
    if argv is not None:
        word = Path(argv[0]).stem.lower()
        return ["command only prints or performs no check"] if word in SAYS_NOTHING else []
    out = []
    words = [re.sub(''')
        text = replace(text, '    q = subprocess.Popen([shell(), "-c", note + "set -e -o pipefail\\n" + command], cwd=where, env=env, stdin=subprocess.DEVNULL,', '''    argv = native_argv(command)
    if argv is None:
        argv = [shell(), "-c", note + "set -e -o pipefail\\n" + command]
    try:
        q = subprocess.Popen(argv, cwd=where, env=env, stdin=subprocess.DEVNULL,''')
        text = replace(text, '                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **own)\n    try:', '''                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **own)
    except OSError as e:
        return 127, hidden(str(e)), round(time.time() - begun, 1)
    try:''')
        text = replace(text, "without it, the newest one of this chat is used.", "explicit selection is required for existing proofs.")
        text = replace(text, "for a Stop hook: is anything unproved? Nothing calls it unless the person connects it", "unsupported; finish or pause explicitly")
        text = replace(text, "A project's proof is in Projects/<project>/checks/<name>/, any other in Projects/_proof/<name>/.", "A project's proof is in PROJECTS_HOME/<project>/checks/<name>/, any other in PROJECTS_HOME/_proof/<name>/.")
        return text
    if path == "token-optimization/scripts/quiet.py":
        text = replace(text, 'os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"), ', "")
        text = replace(text, 'folder = Path(tempfile.gettempdir()) / "token-optimization"', 'folder = Path(tempfile.mkdtemp(prefix="essentials-quiet-"))')
        text = section(text, "    folder.mkdir(exist_ok=True)", "    path = folder", "    # A fresh run owns its own log directory; never delete other runs.")
        return text
    if path == "internalize/scripts/repos.py":
        text = replace(text, 'files that name Claude\'s own setup:', 'files that name agent-specific setup:')
        return text
    if path == "memory-engine/templates/AGENTS.md":
        text = replace(text, 'Made and checked by the `/memory-engine` skill in Claude.', 'Maintained by the memory-engine skill when authorized. Explicit user and host instructions take precedence; adapt to the current task and avoid ritual checks on unrelated work.')
        return text
    if path == "essentials/templates/project/steps.json":
        import json
        obj = json.loads(text)
        for item in obj["steps"]:
            item["owner"] = "assistant" if item["id"] != "s4" else "assistant; user for unresolved decisions"
            if item["id"] == "s4":
                item["title"] = "Settle the plan within authorized scope"
                item["check"] = "Every step has an owner and observable check; material user-only decisions are identified"
        return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    if path == "essentials/templates/project/04_plan/CONTEXT.md":
        text = replace(text, "keep them separate from Claude's. Pick at most five skills, each with one job.", "keep them separate from assistant-owned work. Load only the workflows needed.")
        return replace(text, "The person has said yes. Only then mark s4 done.", "Material user-only decisions are settled or marked as blockers; an implementation request already authorizes in-scope reversible work.")
    if path == "essentials/templates/project/05_work/CONTEXT.md":
        return replace(text, "Spending, publishing, sending and deleting need the person's yes.", "Respect actual host permissions and user scope for spending, publishing, sending and deletion; do not invent authorization.")
    if path == "debug/references/techniques.md":
        return section(text, "- **Backend / CLI stacks", "## Condition-based waiting", """- **Backend / CLI:** use an available native debugger or runtime instrumentation to inspect the suspect boundary, stack frame and actual values. A connected debug adapter can help on a difficult case; do not assume it is installed or install it without authorization.
- **Web / frontend:** use available browser/devtools inspection for the actual page, console, network requests and rendered state. Inspect the earliest failure and its input. An empty console alone does not prove a page worked. Use isolated approved tooling if the native tool is unavailable; otherwise explain the limitation.""")
    if path == "proof/templates/page.html":
        text = replace(text, "Claude didn't write the result, but it did choose the command.", "The helper recorded the output of a command selected by the assistant.")
        text = replace(text, "Claude looked and described it.", "The assistant reported a manual visual observation; the host read is not independently authenticated.")
        return replace(text, "A second Claude has to check it too.", "An independent reviewer is required; provenance cannot be authenticated by this helper.")
    if path == "memory-engine/references/formats.md":
        return replace(text, "another Claude says", "another assistant says")
    if path == "memory-engine/references/after-a-mistake.md":
        return replace(text, "`~/.claude/skill-ledger.md`", "the user-approved cross-project skill ledger, if one exists")
    if path == "proof/references/kinds.md":
        return replace(text, "asking Claude if the rule helps", "asking the model if the rule helps")
    if path == "coordinator2/references/three-layers.md":
        return replace(text, "led Claude there", "led the model there")
    if path == "consultant/references/delegation.md":
        text = replace(text, "A scheduled Claude task", "A native scheduled task, if authorized and supported")
        text = replace(text, "Claude with the matching skill", "The current model with the matching skill")
        return replace(text, "Claude, here", "The current conversation")
    if path == "internalize/references/repos.md":
        text = replace(text, 'For tokens, `measure.py` in the `token-optimization` skill does it.', 'For efficiency, use available native telemetry or matched task observations; do not estimate undocumented tokens.')
        text = replace(text, "the files that touch Claude's own setup.", "the files that touch agent-specific setup.")
        text = replace(text, "because each extra step sends the whole chat again (`token-optimization`).", "when the host can batch independent reads (`token-optimization`).")
        text = replace(text, "Show the verdicts and the conflicts, and wait for their yes.", "Show the verdicts and material conflicts. An explicit implementation request already authorizes reversible work in scope; request a decision only for unresolved material choices.")
        return replace(text, "After the yes, write", "Once the design is settled, write")
    raise ValueError(f"no reviewed adapter for {path}")
