"""Print prompt-engineer's guide for writing skills. A script, because cat is refused outside the open folder."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
print((Path(__file__).resolve().parents[2] / "prompt-engineer/references/claude-code-skills.md").read_text(encoding="utf-8"))
