import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import port


def run(script, *args, cwd, input=None, env=None):
    return subprocess.run([sys.executable, "-I", str(script), *args], cwd=cwd,
                          input=input, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={**os.environ, "PYTHONUTF8": "1", **(env or {})}, timeout=80)


class PortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="essentials-port-tests-")
        cls.work = Path(cls.tmp.name)
        cls.dist = cls.work / "dist"
        for target in port.TARGETS:
            port.build(port.ROOT, target, cls.dist)
        cls.native = cls.dist / "openai"
        cls.local = cls.dist / "codex"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def assert_ok(self, p):
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def sandbox(self, name):
        p = self.work / name
        p.mkdir()
        return p

    def test_all_skills_and_public_hook_free(self):
        for target in port.TARGETS:
            folder = self.dist / target
            m = json.loads((folder / "BUILD-MANIFEST.json").read_text())
            self.assertEqual(len(m["skills"]), 14)
            current = port.inventory(folder)
            current.pop("BUILD-MANIFEST.json")
            self.assertEqual(m["files"], current)
            self.assertEqual((folder / "hooks").exists(), target == "codex-hooks")
            with zipfile.ZipFile(self.dist / f"essentials-{target}.zip") as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()), set(port.inventory(folder)))
        manifest = json.loads((self.native / "plugin.json").read_text())
        self.assertEqual(manifest["$schema"], port.SCHEMA)

    def test_reproducible(self):
        alternate = self.sandbox("reproduce")
        for target in port.TARGETS:
            result = port.build(port.ROOT, target, alternate)
            self.assertEqual(port.sha((self.dist / f"essentials-{target}.zip").read_bytes()), result["zip_sha256"])

    def test_upstream_drift_and_new_skill_fail(self):
        clone = self.sandbox("source-drift")
        shutil.copytree(port.ROOT / "skills", clone / "skills")
        shutil.copytree(HERE, clone / "ports/openai", ignore=shutil.ignore_patterns("__pycache__"))
        p = clone / "skills/debug/SKILL.md"
        original = p.read_bytes()
        p.write_bytes(original + b"\nnew source line")
        with self.assertRaisesRegex(ValueError, "source changed"):
            port.compile_one(clone, "openai", clone / "build-one")
        p.write_bytes(original)
        (clone / "skills/new").mkdir()
        (clone / "skills/new/SKILL.md").write_text("new")
        with self.assertRaisesRegex(ValueError, "source map mismatch"):
            port.compile_one(clone, "openai", clone / "build-two")

    def test_bad_frontmatter_or_ref_rejected(self):
        clone = self.sandbox("lint-mutant")
        shutil.copytree(self.native, clone / "native")
        file = clone / "native/skills/debug/SKILL.md"
        file.write_text(file.read_text(encoding="utf-8") + "\nUse ${CLAUDE_PLUGIN_ROOT}.", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsupported directive"):
            port.validate(clone / "native", "openai", {p.parent.name for p in (self.native/"skills").glob("*/SKILL.md")})

    def test_memory_and_request_round_trip(self):
        work = self.sandbox("memory")
        script = self.native / "skills/memory-engine/scripts/memory.py"
        home = work / "projects"
        env = {"PROJECTS_HOME": str(home)}
        self.assert_ok(run(script, "new", "Test project", cwd=work, env=env))
        p = home / "test-project"
        self.assertTrue((p / "CONTEXT.md").is_file())
        self.assertFalse((home / "CLAUDE.md").exists())
        self.assert_ok(run(script, "request", "test-project", "port", "Keep proof", "Keep proof", cwd=work, env=env))
        report = run(script, "requests", "test-project", cwd=work, env=env)
        self.assert_ok(report)
        self.assertIn("Keep proof", report.stdout)
        (p / "evidence.txt").write_text("Proof retained successfully", encoding="utf-8")
        self.assert_ok(run(script, "settle", "test-project", "r1", "done", str(p/"evidence.txt"), "Proof retained successfully", cwd=work, env=env))
        self.assertIn("done", run(script, "requests", "test-project", cwd=work, env=env).stdout)
        self.assertNotEqual(run(script, "close", cwd=work, env=env).returncode, 0)
        other = work / "outside"
        other.mkdir()
        (other/"CONTEXT.md").write_text("outside")
        self.assertNotEqual(run(script, "start", str(other), cwd=work, env=env).returncode, 0)

    def test_project_template_and_default_location(self):
        work = self.sandbox("project")
        script = self.local / "skills/essentials/scripts/project.py"
        env = {"PROJECTS_HOME": ""}
        self.assert_ok(run(script, "new", "Example", cwd=work, env=env))
        p = work / ".essentials/projects/example"
        self.assertTrue((p/"01_brief/CONTEXT.md").is_file())
        self.assertTrue((p/"05_work/CONTEXT.md").is_file())
        self.assertNotIn("Claude", (p/"steps.json").read_text(encoding="utf-8"))
        self.assert_ok(run(script, "start", "example", cwd=work, env=env))

    def test_proof_real_red_green_and_provenance(self):
        work = self.sandbox("proof")
        script = self.native / "skills/proof/scripts/proof.py"
        env = {"PROJECTS_HOME": str(work / "projects")}
        app = work / "app"
        app.mkdir()
        value = app / "value.txt"
        value.write_text("bad")
        (app / "check.py").write_text("from pathlib import Path\nassert Path('value.txt').read_text() == 'good'\nprint('observed good value')\n")
        command = json.dumps([sys.executable, "check.py"])
        plan = {"title": "real-check", "kind": "app", "level": "normal",
                "why": "Verify actual app behavior", "asked": "Value becomes good",
                "work": [str(app)], "checks": [{"id": "value", "asked": "value",
                    "check": "actual file is good", "run": command}]}
        self.assert_ok(run(script, "plan", cwd=work, env=env, input=json.dumps(plan)))
        red = run(script, "--in", "real-check", "run", "value", cwd=work, env=env)
        self.assertNotEqual(red.returncode, 0)
        self.assertIn("AssertionError", red.stdout)
        value.write_text("good")
        self.assert_ok(run(script, "--in", "real-check", "run", "value", cwd=work, env=env))
        self.assert_ok(run(script, "--in", "real-check", "finish", cwd=work, env=env))
        p = work / "projects/_proof/real-check"
        self.assertTrue((p/"proof.html").is_file())
        self.assertTrue((p/"proof.md").read_text(encoding="utf-8").startswith("pass"))
        self.assertNotEqual(run(script, "status", cwd=work, env=env).returncode, 0)
        self.assertNotEqual(run(script, "--in", "real-check", "second", "value", "pass", "fake reviewer result", cwd=work, env=env).returncode, 0)
        value.write_text("bad again")
        self.assertNotEqual(run(script, "--in", "real-check", "finish", cwd=work, env=env).returncode, 0)
        rec = p/"record.jsonl"
        rec.write_text(rec.read_text(encoding="utf-8").replace("actual file is good", "fake evidence"), encoding="utf-8")
        self.assertNotEqual(run(script, "--in", "real-check", "status", cwd=work, env=env).returncode, 0)

    def test_quiet_preserves_failure(self):
        work = self.sandbox("quiet")
        script = self.native / "skills/token-optimization/scripts/quiet.py"
        p = run(script, "--", sys.executable, "-c", "print('actual diagnostic'); raise SystemExit(9)", cwd=work)
        self.assertEqual(p.returncode, 9, p.stdout + p.stderr)
        self.assertIn("actual diagnostic", p.stdout)

    def test_installer_dry_run_conflict_and_rollback(self):
        work = self.sandbox("installer")
        script = self.local / "install_skills.py"
        dest = work / "skills"
        self.assert_ok(run(script, "--dest", str(dest), cwd=work))
        self.assertFalse(dest.exists())
        dest.mkdir()
        (dest / "debug").mkdir()
        (dest / "debug/SKILL.md").write_text("user-owned")
        self.assertNotEqual(run(script, "--dest", str(dest), "--apply", cwd=work).returncode, 0)
        self.assertEqual((dest / "debug/SKILL.md").read_text(), "user-owned")
        clean = work / "clean"
        self.assert_ok(run(script, "--dest", str(clean), "--apply", cwd=work))
        self.assertEqual(len(list(clean.glob("*/SKILL.md"))), 14)
        backup, = list(work.glob(".essentials-backup-*"))
        self.assert_ok(run(script, "--dest", str(clean), "--rollback", str(backup), cwd=work))
        self.assertEqual(len(list(clean.glob("*/SKILL.md"))), 14)
        self.assert_ok(run(script, "--dest", str(clean), "--rollback", str(backup), "--apply", cwd=work))
        self.assertEqual(len(list(clean.glob("*/SKILL.md"))), 0)

    def test_hook_receipts_are_fresh_and_same_session(self):
        work = self.sandbox("hooks")
        script = self.dist / "codex-hooks/hooks/probe.py"
        self.assertNotEqual(run(script, "check", cwd=work).returncode, 0)
        self.assert_ok(run(script, "arm", cwd=work))
        def event(name, session):
            return run(script, "hook", cwd=work, input=json.dumps({"cwd": str(work),
                "session_id": session, "hook_event_name": name, "turn_id": "test-turn"}))
        self.assert_ok(event("SessionStart", "fixture-one"))
        self.assertNotEqual(run(script, "check", cwd=work).returncode, 0)
        self.assert_ok(event("UserPromptSubmit", "fixture-two"))
        self.assertNotEqual(run(script, "check", cwd=work).returncode, 0)
        self.assert_ok(event("UserPromptSubmit", "fixture-one"))
        self.assert_ok(run(script, "check", cwd=work))
        self.assert_ok(run(script, "arm", cwd=work))
        self.assertNotEqual(run(script, "check", cwd=work).returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
