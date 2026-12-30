"""Print prompt-engineer's guide for writing skills; with "both", also the page that holds a skill against the model.
With "gpt", the guide for a page that GPT reads; with "all", everything, for a page that both read.
A script, because cat is refused outside the open folder."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
from config import GPT_GUIDES, GUIDES, SKILLS_DIR  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
for guide in {"both": GUIDES, "gpt": GPT_GUIDES, "all": (*GUIDES, *GPT_GUIDES)}.get("".join(sys.argv[1:]), GUIDES[:1]):
    print((SKILLS_DIR / guide).read_text(encoding="utf-8"))
