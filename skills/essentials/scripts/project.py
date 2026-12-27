#!/usr/bin/env python3
"""The memory-engine's commands, plus the five stages of an /essentials project.

    project.py list | new "Name" | start PROJECT | recheck PROJECT STEP pass|fail "what you saw"
    project.py topic PROJECT area/subject "what it covers" | check PROJECT
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# memory-engine sits beside this skill, or in its own plugin, or in the person's skills folder.
PLACES = [HERE.parents[1] / "memory-engine", HERE.parents[3] / "memory-engine" / "skills" / "memory-engine",
          Path.home() / ".claude" / "skills" / "memory-engine"]
ENGINE = next((p / "scripts" for p in PLACES if (p / "scripts" / "memory.py").is_file()), None)
if ENGINE is None:
    sys.exit("fail: the memory-engine skill is missing; looked in " + "; ".join(str(p) for p in PLACES))
sys.path.insert(0, str(ENGINE))
sys.dont_write_bytecode = True
import memory  # noqa: E402

STAGES = ["01_brief", "02_diagnosis", "03_research", "04_plan", "05_work"]
OUTPUTS = {"s1": "01_brief/brief.md", "s2": "02_diagnosis/diagnosis.md", "s3": "03_research/findings.md"}


def stage_problems(folder, steps, status):
    """Done must mean that the work exists, not only that a box is ticked."""
    if not any((folder / s).is_dir() for s in STAGES):
        return []   # made with /memory-engine alone, so it has no stages
    has_text = lambda rel: bool(memory.read(folder / rel).strip())
    done = [s for s in steps if s.get("done")]
    out = [f"missing {s}/CONTEXT.md" for s in STAGES if not (folder / s / "CONTEXT.md").is_file()]
    out += [f"{s['id']}: done but {OUTPUTS[s['id']]} is missing or empty"
            for s in done if s["id"] in OUTPUTS and not has_text(OUTPUTS[s["id"]])]
    all_done = bool(steps) and len(done) == len(steps)
    if any("/05_work/" in "/" + str(s.get("evidence") or "") for s in done) or status == "finished":
        if not has_text("04_plan/plan.md"):
            out.append("work was done without a plan: 04_plan/plan.md is missing or empty")
    if status == "finished":
        if not all_done:
            out.append("status is finished but some steps are not done")
        if not any(p.is_file() and p != folder / "05_work/CONTEXT.md" for p in (folder / "05_work").rglob("*")):
            out.append("status is finished but 05_work holds no result")
    elif all_done:
        out.append("every step is done: add the next steps, or set status: finished")
    return out


if __name__ == "__main__":
    sys.exit(memory.main(sys.argv[1:], HERE.parent / "templates" / "project", stage_problems))
