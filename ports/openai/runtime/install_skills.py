#!/usr/bin/env python3
"""Optional direct skill installation; native plugin install is preferred.

Dry-run by default, conflicts fail before changes. Upgrade only unchanged
managed skills. Every applied transaction has a retained rollback directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

RECEIPT = ".essentials-install.json"
SOURCE = Path(__file__).resolve().parent / "skills"


def tree_hash(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"not an ordinary skill folder: {root}")
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"symlink not supported: {p}")
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0")
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def read_receipt(dest):
    p = dest / RECEIPT
    if not p.exists():
        return {}
    if p.is_symlink():
        raise ValueError("receipt is a symbolic link")
    obj = json.loads(p.read_text(encoding="utf-8"))
    if obj.get("schema") != 1 or not isinstance(obj.get("skills"), dict):
        raise ValueError("unrecognized install receipt")
    return obj["skills"]


def save_receipt(dest, files):
    # An empty previous receipt is restored as an empty managed set, not deleted.
    temp = dest / (RECEIPT + ".tmp")
    with temp.open("x", encoding="utf-8") as f:
        json.dump({"schema": 1, "skills": files}, f, indent=2, sort_keys=True)
    temp.replace(dest / RECEIPT)


def verify_dest(dest):
    if dest.is_symlink() or dest.exists() and not dest.is_dir():
        raise ValueError("destination must be an ordinary directory")
    return dest.resolve()


def install(dest, apply=False, update=False):
    dest = verify_dest(dest)
    if dest.is_relative_to(SOURCE.resolve()) or SOURCE.resolve().is_relative_to(dest):
        raise ValueError("source and destination overlap")
    expected = {p.name: tree_hash(p) for p in sorted(SOURCE.iterdir())
                if p.is_dir() and (p / "SKILL.md").is_file()}
    if not expected:
        raise ValueError("no skills in package")
    old = read_receipt(dest)
    changes = []
    for name, digest in expected.items():
        p = dest / name
        if p.exists() or p.is_symlink():
            actual = tree_hash(p)
            if old.get(name) != actual:
                raise ValueError(f"unmanaged or modified skill {p}; leave it intact, choose a different destination")
            if actual == digest:
                continue
            if not update:
                raise ValueError(f"managed update requires --update: {p}")
        changes.append(name)
    print(f"{'Apply' if apply else 'Dry run'}: {len(changes)} skill(s) to {dest} (no unrelated files touched)")
    if not apply or not changes:
        return
    dest.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=".essentials-backup-", dir=dest.parent))
    (backup / "old").mkdir()
    (backup / "new").mkdir()
    for name in changes:
        shutil.copytree(SOURCE / name, backup / "new" / name)
    new = {**old, **expected}
    (backup / "transaction.json").write_text(json.dumps({"destination": str(dest), "old": old,
        "new": new, "changes": changes}, indent=2), encoding="utf-8")
    moved, installed = [], []
    try:
        for name in changes:
            if (dest / name).exists():
                if tree_hash(dest / name) != old[name]:
                    raise ValueError(f"skill changed during installation: {name}")
                (dest / name).rename(backup / "old" / name)
                moved.append(name)
            (backup / "new" / name).rename(dest / name)
            installed.append(name)
        save_receipt(dest, new)
    except Exception:
        for name in reversed(installed):
            (dest / name).rename(backup / "new" / name)
        for name in reversed(moved):
            (backup / "old" / name).rename(dest / name)
        raise
    print(f"Installed; rollback directory: {backup}")


def rollback(dest, backup, apply=False):
    dest = verify_dest(dest)
    backup = backup.resolve()
    if backup.parent != dest.parent or not backup.name.startswith(".essentials-backup-"):
        raise ValueError("backup must be a transaction sibling of the destination")
    txn = json.loads((backup / "transaction.json").read_text(encoding="utf-8"))
    if txn.get("destination") != str(dest) or read_receipt(dest) != txn.get("new"):
        raise ValueError("installation changed after this transaction; rollback refused")
    for name in txn["changes"]:
        if not name or Path(name).name != name or name in {".", ".."}:
            raise ValueError("invalid backup skill name")
        if tree_hash(dest / name) != txn["new"][name] or (backup / "new" / name).exists():
            raise ValueError(f"changed after installation: {name}")
        if name in txn["old"] and tree_hash(backup / "old" / name) != txn["old"][name]:
            raise ValueError(f"backup changed: {name}")
    print(f"{'Apply' if apply else 'Dry run'}: rollback {len(txn['changes'])} skill(s)")
    if not apply:
        return
    moved, restored = [], []
    try:
        for name in txn["changes"]:
            (dest / name).rename(backup / "new" / name)
            moved.append(name)
            if name in txn["old"]:
                (backup / "old" / name).rename(dest / name)
                restored.append(name)
        save_receipt(dest, txn["old"])
    except Exception:
        for name in reversed(restored):
            (dest / name).rename(backup / "old" / name)
        for name in reversed(moved):
            (backup / "new" / name).rename(dest / name)
        raise
    print("Rolled back. Removed versions remain in the backup.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dest", type=Path, required=True)
    p.add_argument("--apply", action="store_true", help="otherwise dry run")
    p.add_argument("--update", action="store_true")
    p.add_argument("--rollback", type=Path)
    a = p.parse_args()
    try:
        if a.rollback:
            rollback(a.dest, a.rollback, a.apply)
        else:
            install(a.dest, a.apply, a.update)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"INSTALL REFUSED: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
