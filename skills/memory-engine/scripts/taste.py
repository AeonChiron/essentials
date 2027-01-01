#!/usr/bin/env python3
"""What a person likes and rejects, one short page for each kind of work. Nothing here is read at the start of a chat:
cobra's brief names the kind of work, and only that page opens.

    python -I taste.py show [KIND]                                   the pages there are, or one page
    python -I taste.py add KIND likes|avoid "one line" --said "their exact words"
    python -I taste.py drop KIND "the line or its first words"

The kind `always` holds for everything they get, so it takes three lines at most. Any other page takes twelve.
"""
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))
from config import PROJECTS  # noqa: E402

FOLDER = PROJECTS / "_taste"        # memory.py passes over names that start with _
MOST, MOST_ALWAYS, LONG = 12, 3, 160


def lines(kind):
    try:
        return [ln for ln in (FOLDER / f"{kind}.md").read_text(encoding="utf-8").splitlines() if ln.startswith("- ")]
    except OSError:
        return []


def kinds():
    return sorted(p.stem for p in FOLDER.glob("*.md") if p.stem != "always") if FOLDER.is_dir() else []


def for_work(kind):
    """What cobra's brief prints for this kind of work: the page itself, because it is short."""
    found = [*lines("always"), *lines(kind)]
    if found:
        return f"What they like and reject in {kind}:\n" + "\n".join(found)
    known = f" There are pages for: {', '.join(kinds())}." if kinds() else ""
    return f"Nothing is known yet about their taste in {kind}.{known}"


def save(kind, found):
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{kind}.md").write_text(f"# {kind}\n\n" + "".join(ln + "\n" for ln in found), encoding="utf-8", newline="\n")


def add(kind, side, line, said):
    line, said, found = " ".join(line.split()), " ".join(said.split()).replace('"', "'"), lines(kind)
    most = MOST_ALWAYS if kind == "always" else MOST
    if side not in ("likes", "avoid") or not line or not said:
        return "usage: add KIND likes|avoid \"one line\" --said \"their exact words\". Only what they said themselves goes in"
    if len(line) > LONG:
        return f"too long: say it in {LONG} characters"
    if any(ln.startswith(f"- {side}: {line} (") for ln in found):
        return ""
    if len(found) >= most:
        return f"{kind} is full ({most} lines). Join two lines or drop the weakest first:\n" + "\n".join(found)
    save(kind, [*found, f"- {side}: {line} (\"{said[:200]}\", {time.strftime('%Y-%m-%d')})"])
    return ""


def main(argv):
    said = ""
    if "--said" in argv:
        i = argv.index("--said")
        said, argv = " ".join(argv[i + 1:i + 2]), argv[:i] + argv[i + 2:]
    if argv[:1] == ["show"] and len(argv) == 1:
        return print("Pages: " + (", ".join([*(["always"] if lines("always") else []), *kinds()]) or "none yet"))
    if len(argv) < 2 or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", argv[1]):
        sys.exit(__doc__)
    verb, kind = argv[:2]
    if verb == "show" and len(argv) == 2:
        return print(for_work(kind))
    if verb == "add" and len(argv) == 4:
        problem = add(kind, argv[2], argv[3], said)
        return sys.exit(problem) if problem else print(f"Saved for {kind}. " + ("It holds for everything they get." if kind == "always" else "It opens only with work of that kind."))
    if verb == "drop" and len(argv) == 3:
        gone = [ln for ln in lines(kind) if argv[2] in ln]
        if len(gone) != 1:
            sys.exit(f"{len(gone)} lines hold those words; name one")
        save(kind, [ln for ln in lines(kind) if ln != gone[0]])
        return print(f"Dropped: {gone[0]}")
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
