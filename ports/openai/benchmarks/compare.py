#!/usr/bin/env python3
"""Compare recorded matched evaluations; never auto-certify a release."""
import argparse
import json
from pathlib import Path
from statistics import median


def quality(record):
    checks = list(record["artifact_checks"].values()) + [r["verdict"] for r in record["manual_review"]]
    if record["returncode"] != 0 or any(v is False for v in checks):
        return "fail"
    if not checks or any(v is None for v in checks):
        return "unreviewed"
    if any(v is not True for v in checks):
        raise ValueError("check verdict must be true, false or null")
    return "pass"


def compare(records):
    pairs = {}
    for row in records:
        key = (row["case"],row["split"],row["repeat"],row["model"],row["effort"],row["package_manifest_sha256"])
        if row["arm"] not in {"native","essentials"} or row["arm"] in pairs.setdefault(key,{}):
            raise ValueError("duplicate or invalid arm")
        pairs[key][row["arm"]] = row
    missing = sum(set(x) != {"native","essentials"} for x in pairs.values())
    matched = [p for p in pairs.values() if set(p) == {"native","essentials"}]
    results = []
    for pair in matched:
        before, after = pair["native"], pair["essentials"]
        results.append({"case":before["case"],"repeat":before["repeat"],
                        "split":before["split"],"native":quality(before),"essentials":quality(after),
                        "seconds_delta":after["seconds"]-before["seconds"],
                        "observed_tool_items_delta":after["metrics"]["observed_completed_command_or_mcp_items"]-before["metrics"]["observed_completed_command_or_mcp_items"]})
    return {"matched_pairs":len(matched),"unmatched":missing,
            "regressions":[p for p in results if p["native"]=="pass" and p["essentials"]=="fail"],
            "unreviewed":[p for p in results if "unreviewed" in (p["native"],p["essentials"])],
            "candidate_failures":[p for p in results if p["essentials"]=="fail"],
            "median_seconds_delta":median([p["seconds_delta"] for p in results]) if results else None,
            "pairs":results,"release_certified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs",type=Path)
    a=p.parse_args()
    print(json.dumps(compare([json.loads(l) for l in a.runs.read_text(encoding="utf-8").splitlines() if l.strip()]),indent=2))


if __name__=="__main__":
    main()
