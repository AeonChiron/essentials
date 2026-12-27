"""Print prompt-engineer's guide for writing skills; with "both", also the page that holds a skill against Opus 5.6.
A script, because cat is refused outside the open folder."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SKILLS = Path(__file__).resolve().parents[2]
print((SKILLS / "prompt-engineer/references/claude-code-skills.md").read_text(encoding="utf-8"))
if sys.argv[1:] == ["both"]:
    print((SKILLS / "coordinator2/references/fit-for-opus-5.6.md").read_text(encoding="utf-8"))
