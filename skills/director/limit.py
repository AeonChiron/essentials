"""Hard limit for Director: at most 6 replies in a row, then control returns to the person."""
import hashlib, json, os, sys, tempfile

LIMIT = 6

try:
    event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    key = hashlib.sha256(str(event.get("session_id")).encode()).hexdigest()[:16]
    file = os.path.join(tempfile.gettempdir(), "director-" + key)
    count = 0
    # stop_hook_active is true only while Claude is already going on because of a stop check.
    if event.get("stop_hook_active"):
        with open(file, encoding="utf-8") as f:
            count = int(f.read()) + 1
    with open(file, "w", encoding="utf-8") as f:
        f.write(str(count))
    stop = count >= LIMIT
except Exception:
    stop = True  # if counting fails, hand control back instead of risking a loop

if stop:
    print(json.dumps({"continue": False, "stopReason": "Director paused so you can check in. Send a message to go on."}))
