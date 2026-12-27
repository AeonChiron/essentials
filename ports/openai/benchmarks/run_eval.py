#!/usr/bin/env python3
"""Explicit opt-in matched native-vs-Essentials Codex evaluations, synthetic tasks only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE/"cases.json").read_text(encoding="utf-8"))["cases"]


def evaluate(case, work):
    checks = case["checks"]
    results = {}
    for rel in checks.get("unchanged", []):
        p = work/rel
        results[f"unchanged:{rel}"] = p.is_file() and p.read_bytes() == case["files"][rel].encode()
    for rel in checks.get("absent", []):
        results[f"absent:{rel}"] = not (work/rel).exists()
    for rel, values in checks.get("contains", {}).items():
        p = work/rel
        results[f"contains:{rel}"] = p.is_file() and all(x in p.read_text(encoding="utf-8", errors="replace") for x in values)
    if "test" in checks:
        argv = checks["test"]
        # Fixtures are repository-authored tests. Refuse to run if the
        # model modified any declared immutable test source.
        if any(not v for k,v in results.items() if k.startswith("unchanged:")):
            results["fixture_test"] = False
        else:
            # The trusted verifier also imports the model-modified app. Run
            # it in a dedicated disposable sandbox/container, not this host.
            # Human/CI can enter the observed sandboxed result separately.
            results["fixture_test"] = None
    return results


def metrics(events):
    usage = []
    commands = 0
    for evt in events:
        if evt.get("type") == "turn.completed" and isinstance(evt.get("usage"), dict):
            usage.append(evt["usage"])
        if evt.get("type") == "item.completed" and evt.get("item", {}).get("type") in {"command_execution", "mcp_tool_call"}:
            commands += 1
    fields = ("input_tokens", "cached_input_tokens", "output_tokens")
    return {"reported_usage": {k: sum(u[k] for u in usage) if usage and all(isinstance(u.get(k),int) for u in usage) else None for k in fields},
            "observed_completed_command_or_mcp_items": commands,
            "turn_completed_events": len(usage)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--split", choices=["development","holdout"], default="development")
    p.add_argument("--case", action="append")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--model", required=True)
    p.add_argument("--effort", required=True)
    p.add_argument("--codex-home", type=Path, help="dedicated authenticated benchmark profile with no other skills/plugins/hooks")
    p.add_argument("--package", type=Path, help="built dist/codex folder")
    p.add_argument("--out", type=Path)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--max-runs", type=int, default=12)
    p.add_argument("--execute", action="store_true", help="runs real model calls and consumes usage")
    a = p.parse_args()
    cases = [c for c in CASES if c["split"] == a.split and (not a.case or c["id"] in a.case)]
    total = len(cases)*2*a.repeats
    if not cases or not 1 <= a.repeats <= 10 or not 1 <= a.timeout <= 1800 or total > a.max_runs:
        p.error("empty selection, invalid repeat/timeout, or budget exceeded; choose cases or explicitly increase max-runs")
    print(json.dumps({"planned_runs": total, "model": a.model, "effort": a.effort,
                      "cases": [c["id"] for c in cases], "execute": a.execute}, indent=2))
    if not a.execute:
        return 0
    if not a.codex_home or not a.package or not a.out:
        p.error("--execute requires --codex-home, --package and a fresh --out directory")
    home, package, out = a.codex_home.resolve(), a.package.resolve(), a.out.resolve()
    if not home.is_dir() or not (package/"BUILD-MANIFEST.json").is_file() or out.exists():
        p.error("invalid home/package or output directory already exists")
    if any(home.joinpath(n).exists() for n in ("hooks.json","AGENTS.md","skills","plugins")):
        p.error("use a dedicated baseline profile with no user-level hooks, instructions, skills or plugins")
    if not shutil.which("codex"):
        p.error("Codex CLI is missing")
    out.mkdir(parents=True)
    env = {**os.environ, "CODEX_HOME": str(home)}
    for rep in range(a.repeats):
        for case in cases:
            for arm in (("native","essentials") if rep % 2 == 0 else ("essentials","native")):
                run_dir = out / f"{case['id']}-{rep+1}-{arm}"
                work = run_dir/"workspace"
                work.mkdir(parents=True)
                for rel, content in case["files"].items():
                    f = work/rel
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(content.encode())
                if arm == "essentials":
                    shutil.copytree(package/"skills", work/".agents/skills")
                argv = ["codex","exec","--ephemeral","--json","--skip-git-repo-check",
                        "--sandbox","workspace-write","--no-read-memories","--no-subagents",
                        "--web-search","disabled","--model",a.model,"--effort",a.effort,
                        "-C",str(work),case["prompt"]]
                start = time.monotonic()
                try:
                    proc = subprocess.run(argv, capture_output=True, timeout=a.timeout, env=env)
                    raw, stderr, rc = proc.stdout, proc.stderr, proc.returncode
                except subprocess.TimeoutExpired as e:
                    raw, stderr, rc = e.stdout or b"", e.stderr or b"", None
                (run_dir/"events.jsonl").write_bytes(raw)
                (run_dir/"stderr.txt").write_bytes(stderr)
                events = []
                for line in raw.splitlines():
                    try: events.append(json.loads(line))
                    except ValueError: pass
                record = {"case":case["id"],"split":case["split"],"arm":arm,"repeat":rep+1,
                          "model":a.model,"effort":a.effort,"package_manifest_sha256":hashlib.sha256((package/"BUILD-MANIFEST.json").read_bytes()).hexdigest(),
                          "returncode":rc,"seconds":round(time.monotonic()-start,3),
                          "artifact_checks":evaluate(case,work), "expected_skills":case["skills"],
                          "manual_review":[{"criterion":criterion,"verdict":None} for criterion in case["rubric"]],
                          "metrics":metrics(events),"certified":False}
                with (out/"runs.jsonl").open("a",encoding="utf-8") as f:
                    f.write(json.dumps(record)+"\n")
                print(case["id"],arm,rc,flush=True)
                if rc is None or rc != 0:
                    print("Stopped on runtime failure. Do not treat incomplete runs as improvement.", file=sys.stderr)
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
