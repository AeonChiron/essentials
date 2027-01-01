"""Hard limit for Director: at most 6 replies in a row without progress, and 24 in all, then control returns to the person.
Progress is a check of `proof` that passed (hooks/rules.py counts them), so a run that gets somewhere isn't cut off."""
import hashlib, json, os, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
LIMIT, MOST = 6, 24


def proved(sid):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hooks"))
        from config import note_file
        return int(note_file(str(sid)).get("proved") or 0)
    except Exception:
        return 0


try:
    event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    key = hashlib.sha256(str(event.get("session_id")).encode()).hexdigest()[:16]
    file = os.path.join(tempfile.gettempdir(), "director-" + key)
    count, total, now = 0, 0, proved(event.get("session_id"))
    # stop_hook_active is true only while Claude is already going on because of a stop check.
    if event.get("stop_hook_active"):
        with open(file, encoding="utf-8") as f:
            count, total, before = map(int, f.read().split())
        count, total = 0 if now > before else count + 1, total + 1
    with open(file, "w", encoding="utf-8") as f:
        f.write(f"{count} {total} {now}")
    stop = count >= LIMIT or total >= MOST
except Exception:
    stop = True  # if counting fails, hand control back instead of risking a loop

if stop:
    print(json.dumps({"continue": False, "stopReason": "Director paused so you can check in. Send a message to go on."}))
