#!/usr/bin/env python3
"""Optional local-only hook activation and fresh session diagnostic.

The probe is not cryptographic proof of runtime origin. Never invoke hook
directly and call that live certification. Only arm/check are user commands.
"""
import argparse
import json
from pathlib import Path
import secrets
import sys
import tempfile
import time

NAME = ".essentials-hook-probe.json"
TTL = 900
EVENTS = ("SessionStart", "UserPromptSubmit")
CONTEXT = ("Essentials is available for substantial work. Use the smallest relevant "
           "skill only when it helps. For quick tasks proceed directly. Follow user, "
           "repo and host rules; never assume permissions or capabilities.")


def save(path, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, prefix=".essentials-probe-") as f:
        json.dump(data, f, indent=2)
        tmp = Path(f.name)
    tmp.replace(path)


def arm(cwd):
    path = cwd / NAME
    if path.is_symlink():
        raise ValueError("probe path cannot be a link")
    data = {"nonce": secrets.token_hex(16), "armed": time.time(),
            "cwd": str(cwd), "receipts": {}}
    save(path, data)
    print("Armed a fresh 15-minute probe. Start a new trusted Codex session in this folder.")


def load(cwd):
    path = cwd / NAME
    if not path.is_file() or path.is_symlink():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("cwd") != str(cwd) or not 0 <= time.time() - data.get("armed", 0) <= TTL:
        return None
    return data


def record(payload):
    event = payload.get("hook_event_name")
    session = payload.get("session_id")
    if event not in EVENTS or not isinstance(session, str) or not session:
        return
    cwd = Path.cwd().resolve()
    if not payload.get("cwd") or Path(payload["cwd"]).resolve() != cwd:
        return
    data = load(cwd)
    if data is None:
        return  # never write ordinary conversation state
    if event == "SessionStart":
        data["receipts"] = {}
    elif data["receipts"].get("SessionStart", {}).get("session") != session or not payload.get("turn_id"):
        return
    data["receipts"][event] = {"nonce": data["nonce"], "session": session,
                              "when": time.time(), "event": event}
    save(cwd / NAME, data)


def check(cwd):
    data = load(cwd)
    if not data:
        print("INCOMPLETE: no fresh probe. Arm, then start a new Codex session.")
        return 1
    receipts = data.get("receipts", {})
    start, submit = (receipts.get(event, {}) for event in EVENTS)
    if not (start and submit and start["session"] == submit["session"]
            and all(r["nonce"] == data["nonce"] and r["event"] == event
                    for event, r in zip(EVENTS, (start, submit)))
            and data["armed"] <= start["when"] <= submit["when"] <= time.time()):
        print("INCOMPLETE: both fresh events from the same session are required. Review /hooks.")
        return 1
    print("Observed SessionStart and UserPromptSubmit receipts for one fresh session.")
    print("Confirm in Codex that these were actual trusted hook invocations; simulated input is not live verification.")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["arm", "hook", "check"])
    a = p.parse_args()
    cwd = Path.cwd().resolve()
    try:
        if a.action == "arm":
            arm(cwd)
        elif a.action == "check":
            return check(cwd)
        else:
            payload = json.loads(sys.stdin.read())
            record(payload)
            if payload.get("hook_event_name") == "SessionStart":
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                         "additionalContext": CONTEXT}}))
    except (OSError, ValueError, TypeError, KeyError) as err:
        # Advisory only. Avoid blocking a user's prompt for a diagnostic failure.
        print(f"Essentials probe unavailable: {type(err).__name__}", file=sys.stderr)
        return 0 if a.action == "hook" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
