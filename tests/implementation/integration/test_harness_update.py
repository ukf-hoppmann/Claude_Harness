"""Integrationstest fuer human-scripts/harness_update.py (Prozessaufruf auf Projekten in Temp-Ordnern)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import REPO_ROOT

SCRIPT = REPO_ROOT / "human-scripts" / "harness_update.py"
TEMPLATE = (REPO_ROOT / "plugin" / "templates" / "config.toml").read_text(encoding="utf-8")
VERSION = json.loads((REPO_ROOT / "plugin/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
# Backlog aus, damit kein Test auf einen laufenden ToDo-Viewer wartet.
CURRENT = TEMPLATE.replace("todo = true", "todo = false", 1)
MANIFEST = Path(".claude-harness/runtime/manifest.json")


class UpdateCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.config = self.project / ".claude-harness" / "config.toml"
        self.config.parent.mkdir()
        self.write_config(CURRENT)

    def write_config(self, text: str) -> None:
        self.config.write_text(text, encoding="utf-8")

    def run_cli(self, *args: str, stdin: str = ""):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.project), "--color", "never", *args],
                              input=stdin, capture_output=True, text=True, timeout=120)


class ConfigStepTest(UpdateCase):
    def test_current_config_needs_nothing(self):
        r = self.run_cli("--yes", "--no-cloud")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Config ist aktuell", r.stdout)
        self.assertIn("Geschrieben: nichts", r.stdout)

    def test_dry_run_writes_nothing(self):
        old = CURRENT.replace("public_api = []\n", "")
        self.write_config(old)
        r = self.run_cli("--yes", "--dry-run", "--no-cloud")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("+public_api = []", r.stdout)
        self.assertEqual(self.config.read_text(encoding="utf-8"), old)

    def test_yes_completes_the_config_and_a_second_run_is_quiet(self):
        self.write_config(CURRENT.replace("public_api = []\n", ""))
        r = self.run_cli("--yes", "--no-cloud")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("public_api = []", self.config.read_text(encoding="utf-8"))
        self.assertIn("zu committen: .claude-harness/config.toml", r.stdout)
        self.assertIn("Config ist aktuell", self.run_cli("--yes", "--no-cloud").stdout)

    def test_new_module_is_a_decision_with_a_safe_default_and_hands_over_to_the_ai(self):
        without = CURRENT.replace("daily = false\n", "")
        self.write_config(without)
        r = self.run_cli("--yes", "--no-cloud")
        self.assertIn("Entscheidung modules.daily: false (Vorgabe wegen --yes)", r.stdout)
        self.assertNotIn("KI noetig", r.stdout)
        self.assertIn("daily = false", self.config.read_text(encoding="utf-8"))
        self.write_config(without)
        r = self.run_cli("--yes", "--no-cloud", "--set", "modules.daily=true")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("daily = true", self.config.read_text(encoding="utf-8"))
        self.assertIn("KI noetig: Modul daily", r.stdout)

    def test_set_with_a_wrong_choice_is_refused_and_writes_nothing(self):
        without = CURRENT.replace("daily = false\n", "")
        self.write_config(without)
        r = self.run_cli("--yes", "--no-cloud", "--set", "modules.daily=maybe")
        self.assertEqual(r.returncode, 1)
        self.assertIn("erlaubt sind true, false", r.stdout)
        self.assertEqual(self.config.read_text(encoding="utf-8"), without)

    def test_unused_set_is_reported(self):
        r = self.run_cli("--yes", "--no-cloud", "--set", "modules.daily=true")
        self.assertIn("--set modules.daily wurde nicht gebraucht", r.stdout)

    def test_question_is_read_from_stdin_and_a_no_keeps_the_file(self):
        without = CURRENT.replace("daily = false\n", "")
        self.write_config(without)
        r = self.run_cli("--no-cloud", stdin="true\nn\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ENTSCHEIDUNG: modules.daily", r.stdout)
        self.assertIn("Config nicht geschrieben", r.stdout)
        self.assertEqual(self.config.read_text(encoding="utf-8"), without)

    def test_confirmation_with_yes_from_stdin_writes(self):
        without = CURRENT.replace("daily = false\n", "")
        self.write_config(without)
        r = self.run_cli("--no-cloud", stdin="true\nj\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("daily = true", self.config.read_text(encoding="utf-8"))

    def test_end_of_input_aborts_without_writing(self):
        without = CURRENT.replace("daily = false\n", "")
        self.write_config(without)
        r = self.run_cli("--no-cloud", stdin="")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Eingabe beendet", r.stdout)
        self.assertEqual(self.config.read_text(encoding="utf-8"), without)


class StopTest(UpdateCase):
    def test_foreign_schema_version_stops_and_changes_nothing(self):
        text = CURRENT.replace("version = 1", "version = 99", 1)
        self.write_config(text)
        r = self.run_cli("--yes")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Schema-Version 99", r.stdout)
        self.assertEqual(self.config.read_text(encoding="utf-8"), text)

    def test_missing_config_points_to_init(self):
        self.config.unlink()
        r = self.run_cli("--yes")
        self.assertEqual(r.returncode, 1)
        self.assertIn("/claude-harness:init", r.stdout)

    def test_unknown_subproject_is_refused(self):
        r = self.run_cli("--yes", "--subproject", "nope")
        self.assertEqual(r.returncode, 1)
        self.assertIn("nicht in [projects] eingetragen", r.stdout)


class CloudStepTest(UpdateCase):
    def test_enabling_writes_a_copy_and_a_second_run_finds_it_current(self):
        r = self.run_cli("--yes", "--set", "cloud.enable=yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("export = true", self.config.read_text(encoding="utf-8"))
        self.assertTrue((self.project / MANIFEST).is_file())
        self.assertIn("Cloud-Kopie", r.stdout.split("Zusammenfassung")[1])
        again = self.run_cli("--yes")
        self.assertIn("Cloud-Kopie ist aktuell", again.stdout)

    def test_default_does_not_enable_the_copy(self):
        r = self.run_cli("--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("cloud.enable: no", r.stdout)
        self.assertFalse((self.project / MANIFEST).exists())

    def test_dry_run_writes_no_copy_and_no_config(self):
        r = self.run_cli("--yes", "--dry-run", "--set", "cloud.enable=yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.config.read_text(encoding="utf-8"), CURRENT)
        self.assertFalse((self.project / ".claude-harness" / "runtime").exists())

    def test_copy_newer_than_the_plugin_is_never_downgraded(self):
        self.run_cli("--yes", "--set", "cloud.enable=yes")
        manifest = self.project / MANIFEST
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["plugin_version"] = "99.0.0"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        before = {p: p.read_bytes() for p in (self.project / ".claude-harness").rglob("*") if p.is_file()}
        r = self.run_cli("--yes")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"neuer als dieses Plugin ({VERSION})", r.stdout)
        after = {p: p.read_bytes() for p in (self.project / ".claude-harness").rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_edited_file_blocks_the_write_unless_allowed(self):
        self.run_cli("--yes", "--set", "cloud.enable=yes")
        skill = next((self.project / ".claude/skills").glob("harness-*/SKILL.md"))
        skill.write_text(skill.read_text(encoding="utf-8") + "\nvon Hand\n", encoding="utf-8")
        edited = skill.read_text(encoding="utf-8")
        refused = self.run_cli("--yes")
        self.assertIn("(edited)", refused.stdout)
        self.assertIn("cloud.overwrite_edited: no", refused.stdout)
        self.assertEqual(skill.read_text(encoding="utf-8"), edited)
        allowed = self.run_cli("--yes", "--set", "cloud.overwrite_edited=yes")
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        self.assertNotIn("von Hand", skill.read_text(encoding="utf-8"))

    def test_remove_needs_an_explicit_decision(self):
        self.run_cli("--yes", "--set", "cloud.enable=yes")
        self.write_config(self.config.read_text(encoding="utf-8").replace("export = true", "export = false"))
        kept = self.run_cli("--yes")
        self.assertIn("cloud.copy_present: keep", kept.stdout)
        self.assertTrue((self.project / MANIFEST).is_file())
        removed = self.run_cli("--yes", "--set", "cloud.copy_present=remove")
        self.assertEqual(removed.returncode, 0, removed.stdout + removed.stderr)
        self.assertFalse((self.project / MANIFEST).exists())

    def test_no_cloud_skips_the_step(self):
        r = self.run_cli("--yes", "--no-cloud")
        self.assertNotIn("Cloud-Kopie ===", r.stdout)


if __name__ == "__main__":
    unittest.main()
