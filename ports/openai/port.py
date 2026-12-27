#!/usr/bin/env python3
"""Build reproducible, independently validated Essentials OpenAI editions."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from adapt import adapt  # noqa: E402

TARGETS = ("openai", "codex", "codex-hooks")
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
DESCRIPTION = "Fourteen focused workflows for project continuity, prompt and skill improvement, research, debugging and verifiable completion."


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def put(dest, rel, data):
    p = dest / rel
    if not p.resolve().is_relative_to(dest.resolve()):
        raise ValueError(f"unsafe package path: {rel}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)


def sources(root):
    skills = root / "skills"
    files = {}
    for p in sorted(skills.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"symbolic link not allowed: {p}")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo"):
            files[p.relative_to(skills).as_posix()] = p
    return files


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p.read_bytes())
            for p in sorted(folder.rglob("*")) if p.is_file()}


def compile_one(root, target, out):
    if target not in TARGETS or out.exists():
        raise ValueError("unknown target or existing build directory")
    port = root / "ports/openai"
    cfg = json.loads((port / "targets.json").read_text(encoding="utf-8"))
    if cfg["schema_version"] != 1:
        raise ValueError("unsupported map")
    actual = sources(root)
    declared = cfg["files"]
    if set(actual) != set(declared):
        raise ValueError(f"source map mismatch: new={sorted(set(actual)-set(declared))}; missing={sorted(set(declared)-set(actual))}")
    skills = {p.split("/")[0] for p in actual if p.count("/") == 1 and p.endswith("/SKILL.md")}
    if set(cfg["skills"]) != skills:
        raise ValueError("skill contract accounting mismatch")
    out.mkdir(parents=True)
    for rel, p in actual.items():
        rule = declared[rel]
        data = p.read_bytes()
        if sha(data) != rule["sha256"]:
            raise ValueError(f"source changed; review mapping before updating pin: {rel}")
        if not rule.get("reason"):
            raise ValueError(f"missing adaptation rationale: {rel}")
        mode = rule["mode"]
        if mode == "exclude":
            continue
        if mode == "override":
            data = (port / "skills" / rel).read_bytes()
        elif mode == "adapt":
            data = adapt(rel, data.decode("utf-8")).encode("utf-8")
        elif mode != "copy":
            raise ValueError(f"unsupported mode: {mode}")
        put(out, "skills/" + rel, data)
    for skill in ("prompt-engineer", "coordinator2"):
        put(out, f"skills/{skill}/references/gpt-guidance.md", (port / "gpt-guidance.md").read_bytes())
    put(out, "skills/proof/references/record-format.md", (port / "proof-record-format.md").read_bytes())
    put(out, "LICENSE", (root / "LICENSE").read_bytes())
    native = {"name": "essentials", "version": cfg["source_version"], "description": DESCRIPTION,
              "repository": "https://github.com/AeonChiron/essentials", "license": "MIT"}
    if target == "openai":
        put(out, "plugin.json", dump({"$schema": SCHEMA, **native}))
    else:
        native.update({"skills": "./skills/", "interface": {"displayName": "Essentials",
                      "shortDescription": "Adaptive project and verification workflows",
                      "longDescription": DESCRIPTION, "category": "Productivity"}})
        if target == "codex-hooks":
            # Optional, local-only. Never publish this ZIP to the public directory.
            native["hooks"] = "./hooks/hooks.json"
            events = {}
            for event in ("SessionStart", "UserPromptSubmit"):
                events[event] = [{"hooks": [{"type": "command", "timeout": 10,
                    "command": 'python3 -I "${PLUGIN_ROOT}/hooks/probe.py" hook',
                    "commandWindows": 'python -I -c "import os,runpy,sys; sys.argv=[\'probe.py\',\'hook\']; runpy.run_path(os.path.join(os.environ[\'PLUGIN_ROOT\'],\'hooks\',\'probe.py\'),run_name=\'__main__\')"'}]}]
            put(out, "hooks/hooks.json", dump({"hooks": events}))
            put(out, "hooks/probe.py", (port / "runtime/probe.py").read_bytes())
        put(out, ".codex-plugin/plugin.json", dump(native))
        put(out, "AGENTS.example.md", (port / "agents.example.md").read_bytes())
        put(out, "install_skills.py", (port / "runtime/install_skills.py").read_bytes())
    # Hook-free public package contains skills and resources only; no installer.
    put(out, "PORT-NOTES.md", f"""# Essentials {target}

Source release: {cfg['source_version']}; port revision: {cfg['port_revision']}.
All {len(skills)} behavioral skill contracts are retained.
This is an OpenAI-specific adaptation, not a Claude runtime emulation.
Use only one edition at a time. Script-backed features are conditional on tool,
permission, Python and workspace availability; read the skill fallback otherwise.
No private transcript scanning, uncalibrated price metrics, forced continued
turns or automatic approval. Runtime performance is not claimed by this build.

See repository docs/OPENAI.md for installation, validation and limitations.
""")
    validate(out, target, skills)
    put(out, "BUILD-MANIFEST.json", dump({"source_version": cfg["source_version"],
        "port_revision": cfg["port_revision"], "target": target,
        "skills": sorted(skills), "files": inventory(out)}))


def validate(folder, target, skills):
    actual = {p.parent.name for p in (folder / "skills").glob("*/SKILL.md")}
    if actual != skills:
        raise ValueError("not all skills were emitted")
    forbidden = ("${CLAUDE_SKILL_DIR}", "${CLAUDE_PLUGIN_ROOT}", "TodoWrite", "allowed-tools:", "disable-model-invocation:", "wake.json", "~/.claude")
    for p in (folder / "skills").rglob("*.md"):
        text = p.read_text(encoding="utf-8")
        for term in forbidden:
            if term in text:
                raise ValueError(f"{p}: unsupported directive {term!r}")
        if p.name == "SKILL.md":
            import re
            if not text.startswith("---\n"):
                raise ValueError(f"missing frontmatter: {p}")
            head = text.split("---", 2)[1]
            if f"name: {p.parent.name}\n" not in head or "description:" not in head:
                raise ValueError(f"invalid name or description: {p}")
            # Frontmatter is deliberately limited to the portable name and description.
            if len(head.strip().splitlines()) != 2:
                raise ValueError(f"unexpected frontmatter: {p}")
            for link in re.findall(r"\]\((references/[^)]+)\)", text):
                if not (p.parent / link).is_file():
                    raise ValueError(f"{p}: missing reference {link}")
    for p in folder.rglob("*.py"):
        compile(p.read_bytes(), str(p), "exec")  # syntax only; no execution
    if target != "codex-hooks" and (folder / "hooks").exists():
        raise ValueError("hook-free edition contains lifecycle hooks")


def archive(folder, file):
    with zipfile.ZipFile(file, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                item = zipfile.ZipInfo(p.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                item.external_attr = 0o100644 << 16
                z.writestr(item, p.read_bytes())


def build(root, target, dist):
    dist.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="essentials-build-", dir=dist) as td:
        a, b = Path(td) / "a", Path(td) / "b"
        compile_one(root, target, a)
        compile_one(root, target, b)
        if inventory(a) != inventory(b):
            raise ValueError("non-deterministic package contents")
        az, bz = Path(td) / "a.zip", Path(td) / "b.zip"
        archive(a, az)
        archive(b, bz)
        if az.read_bytes() != bz.read_bytes():
            raise ValueError("non-deterministic ZIP")
        final, zipped = dist / target, dist / f"essentials-{target}.zip"
        # Never delete an existing output. Identical builds are a no-op;
        # a changed output requires a new dist folder or explicit manual move.
        if final.exists() and (not final.is_dir() or inventory(final) != inventory(a)):
            raise ValueError(f"output already exists and differs: {final}; choose another --out or move prior output yourself")
        if zipped.exists() and zipped.read_bytes() != az.read_bytes():
            raise ValueError(f"ZIP already exists and differs: {zipped}")
        if not final.exists():
            shutil.copytree(a, final)
        if not zipped.exists():
            shutil.copy2(az, zipped)
        return {"target": target, "files": len(inventory(a)), "zip_sha256": sha(az.read_bytes()), "zip": str(zipped)}


def marketplace(dist, target):
    name = "essentials-local" if target == "codex" else "essentials-hooks-local"
    data = dump({"name": name, "interface": {"displayName": "Essentials Local"},
        "plugins": [{"name": "essentials", "source": {"source": "local", "path": "./" + target},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, "category": "Productivity"}]})
    path = dist / ".agents/plugins/marketplace.json"
    if path.exists() and path.read_text(encoding="utf-8") != data:
        raise ValueError("different marketplace exists; choose a fresh --out directory")
    if not path.exists():
        put(dist, ".agents/plugins/marketplace.json", data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", choices=(*TARGETS, "all"), default="all")
    p.add_argument("--out", type=Path, default=ROOT / "dist")
    a = p.parse_args()
    try:
        for target in TARGETS if a.target == "all" else (a.target,):
            print(dump(build(ROOT, target, a.out.resolve())).strip())
        if a.target != "openai":
            marketplace(a.out.resolve(), "codex-hooks" if a.target == "codex-hooks" else "codex")
    except (OSError, ValueError, KeyError) as e:
        print(f"BUILD FAILED: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
