import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import SCRIPTS
from projects import load_projects
from semver import allowed_next, component_statuses, parse_version, status


class VersionTest(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(parse_version("1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version(" 0.10.0\n"), (0, 10, 0))
        for text in ("1.2", "01.2.3", "1.2.3-beta", "1.2.3+build", "v1.2.3", "1.2.3\n4.5.6", ""):
            with self.subTest(text=text):
                self.assertIsNone(parse_version(text))

    def test_allowed_next(self):
        self.assertEqual(allowed_next((1, 4, 2)), [(1, 4, 2), (1, 4, 3), (1, 5, 0), (2, 0, 0)])


class SemverRepoTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name).resolve()
        self.project = base / "project"
        self.data = base / "data"
        self.project.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.write_config()
        self.write("docs/VERSION", "0.1.0\n")
        self.commit("src/app.py", "initial")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-C", str(cwd or self.project), *args], check=True, capture_output=True)

    def write_config(self, semver="", root=None, extra=""):
        config = (root or self.project) / ".claude-harness" / "config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(f"version = 1\n{extra}[modules]\nsemver = true\n[semver]\n{semver}")

    def write(self, path, text, root=None):
        target = (root or self.project) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self, path, message):
        target = self.project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(target.read_text() + "x\n" if target.exists() else "x\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def status(self, name="root"):
        projects = load_projects(self.project)
        return status(projects, projects.get(name))

    def run_script(self, script, *args, payload=None):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project), CLAUDE_PLUGIN_DATA=str(self.data))
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            input=json.dumps(payload or {}),
            capture_output=True,
            text=True,
            env=env,
        )


class StatusTest(SemverRepoTest):
    def untrack_version(self):
        """Leave the version file untracked: the repository then has no release commit."""
        self.git("rm", "-q", "--cached", "docs/VERSION")
        self.git("commit", "-q", "-m", "untrack version")

    def test_without_release_no_step_check(self):
        self.untrack_version()
        self.write("docs/VERSION", "3.0.0\n")
        result = self.status()
        self.assertEqual(result.version, (3, 0, 0))
        self.assertIsNone(result.last_release)
        self.assertEqual(result.findings, [])
        self.assertIsNone(result.unreleased)

    def test_release_commit_is_the_release_without_tags(self):
        self.write("docs/VERSION", "0.2.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Release v0.2.0")
        self.commit("src/app.py", "feature")
        result = self.status()
        self.assertRegex(result.last_release, r"^[0-9a-f]{7} \(release commit\)$")
        self.assertEqual(result.last_version, (0, 2, 0))
        self.assertEqual([c.subject for c in result.unreleased], ["feature"])
        self.assertEqual(result.findings, [])
        for text, ok in (("0.2.0", True), ("0.2.1", True), ("0.3.0", True), ("1.0.0", True),
                         ("0.2.2", False), ("0.1.0", False)):
            with self.subTest(version=text):
                self.write("docs/VERSION", text + "\n")
                self.assertEqual(self.status().findings == [], ok)

    def test_higher_version_of_tag_and_release_commit_wins(self):
        self.git("tag", "v0.1.0")
        self.write("docs/VERSION", "0.1.1\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Release v0.1.1")  # tag v0.1.1 was not fetched
        result = self.status()
        self.assertIn("release commit", result.last_release)
        self.assertEqual(result.last_version, (0, 1, 1))
        self.git("tag", "v0.1.1")
        self.assertEqual(self.status().last_release, "v0.1.1")

    def test_tags_off_ignores_tags(self):
        self.write_config("tags = false\n")
        self.git("tag", "v0.1.0")
        self.git("tag", "v9.0.0")
        result = self.status()
        self.assertIn("release commit", result.last_release)
        self.assertEqual(result.last_version, (0, 1, 0))
        self.assertEqual(result.findings, [])
        output = self.run_script("semver.py", "status").stdout
        self.assertIn("Tags: off", output)
        self.assertNotIn("Tag format", output)

    def test_missing_and_invalid_version_file(self):
        (self.project / "docs/VERSION").unlink()
        self.assertIn("does not exist", self.status().findings[0])
        self.write("docs/VERSION", "1.0\n")
        self.assertIn("MAJOR.MINOR.PATCH", self.status().findings[0])

    def test_step_check_against_last_tag(self):
        self.git("tag", "v0.1.0")
        for text, ok in (("0.1.0", True), ("0.1.1", True), ("0.2.0", True), ("1.0.0", True),
                         ("0.1.2", False), ("0.3.0", False), ("0.2.1", False), ("0.0.9", False)):
            with self.subTest(version=text):
                self.write("docs/VERSION", text + "\n")
                findings = self.status().findings
                self.assertEqual(findings == [], ok, findings)

    def test_highest_tag_by_version_and_foreign_tags_ignored(self):
        self.git("tag", "v0.9.0")
        self.git("tag", "v0.10.0")
        self.git("tag", "vnext")
        self.git("tag", "Other-v5.0.0")
        self.git("tag", "v1.0.0-beta")
        self.write("docs/VERSION", "0.10.0\n")
        result = self.status()
        self.assertEqual(result.last_release, "v0.10.0")
        self.assertEqual(result.findings, [])

    def test_sync_files(self):
        self.write_config('sync = ["package.json", "Cargo.toml"]\n')
        self.write("package.json", '{"name": "x", "version": "0.1.0"}\n')
        findings = self.status().findings
        self.assertEqual(len(findings), 1)
        self.assertIn("Cargo.toml does not exist", findings[0])
        self.write("Cargo.toml", '[package]\nversion = "0.0.9"\n')
        findings = self.status().findings
        self.assertEqual(len(findings), 1)
        self.assertIn("Cargo.toml does not contain 0.1.0", findings[0])
        self.write("Cargo.toml", '[package]\nversion = "0.1.0"\n')
        self.assertEqual(self.status().findings, [])

    def test_unreleased_commits_under_paths(self):
        self.write_config('paths = ["src"]\n')
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "config")
        self.git("tag", "v0.1.0")
        self.commit("src/app.py", "feature")
        self.commit("tests/test_app.py", "tests only")
        result = self.status()
        self.assertEqual([c.subject for c in result.unreleased], ["feature"])

    def test_subprojects_have_own_tags_and_root_excludes_them(self):
        self.write_config(extra='[projects]\nA = "Plugins/A"\n')
        sub = self.project / "Plugins/A"
        self.write_config(root=sub)
        self.write("docs/VERSION", "2.0.0\n", root=sub)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "add A")
        self.git("tag", "v0.1.0")
        self.git("tag", "A-v2.0.0")
        self.commit("Plugins/A/lib.py", "change A")
        root, a = self.status(), self.status("A")
        self.assertEqual(root.last_release, "v0.1.0")
        self.assertEqual(root.unreleased, [])
        self.assertEqual(a.last_release, "A-v2.0.0")
        self.assertEqual(a.tag_prefix, "A-v")
        self.assertEqual([c.subject for c in a.unreleased], ["change A"])
        self.assertEqual(a.findings, [])


class ComponentsTest(SemverRepoTest):
    """Frontend and backend in one repository with separate versions in one version file."""

    def setUp(self):
        super().setUp()
        self.write_config(
            "tags = false\n"
            '[semver.components.frontend]\npaths = ["frontend"]\nsync = ["frontend/package.json"]\n'
            '[semver.components.backend]\npaths = ["backend"]\nsync = ["backend/VERSION.txt"]\n'
        )
        self.write("docs/VERSION", "frontend=1.0.0\nbackend=2.0.0\n")
        self.write("frontend/package.json", '{"version": "1.0.0"}\n')
        self.write("backend/VERSION.txt", "2.0.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Release frontend-v1.0.0 and backend-v2.0.0")

    def statuses(self):
        projects = load_projects(self.project)
        return {s.component: s for s in component_statuses(projects, projects.get("root"))}

    def release(self, name, version, sync):
        lines = {"frontend": "1.0.0", "backend": "2.0.0"}
        text = (self.project / "docs/VERSION").read_text()
        text = text.replace(f"{name}={lines[name]}", f"{name}={version}")
        self.write("docs/VERSION", text)
        self.write(sync, version + "\n" if sync.endswith(".txt") else '{"version": "%s"}\n' % version)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"Release {name}-v{version}")

    def test_each_component_has_its_own_version_and_tag_prefix(self):
        found = self.statuses()
        self.assertEqual(list(found), ["frontend", "backend"])
        self.assertEqual(found["frontend"].version, (1, 0, 0))
        self.assertEqual(found["backend"].version, (2, 0, 0))
        self.assertEqual(found["frontend"].tag_prefix, "frontend-v")
        self.assertEqual(found["backend"].tag_prefix, "backend-v")
        self.assertEqual(found["frontend"].findings, [])
        self.assertEqual(found["backend"].findings, [])

    def test_unreleased_commits_count_per_component(self):
        self.commit("frontend/app.js", "ui change")
        self.commit("backend/api.py", "api change")
        self.commit("docs/notes.md", "docs only")
        both = self.project / "frontend/shared.js"
        both.write_text("x\n")
        (self.project / "backend/shared.py").write_text("x\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "touches both")
        found = self.statuses()
        self.assertEqual([c.subject for c in found["frontend"].unreleased], ["ui change", "touches both"])
        self.assertEqual([c.subject for c in found["backend"].unreleased], ["api change", "touches both"])

    def test_release_of_one_component_leaves_the_other_untouched(self):
        self.commit("frontend/app.js", "ui change")
        self.commit("backend/api.py", "api change")
        self.release("frontend", "1.0.1", "frontend/package.json")
        found = self.statuses()
        self.assertEqual(found["frontend"].last_version, (1, 0, 1))
        self.assertEqual(found["frontend"].unreleased, [])
        self.assertEqual(found["backend"].last_version, (2, 0, 0))
        self.assertEqual([c.subject for c in found["backend"].unreleased], ["api change"])
        self.assertEqual(found["frontend"].findings + found["backend"].findings, [])

    def test_step_check_is_per_component(self):
        self.write("docs/VERSION", "frontend=1.0.2\nbackend=2.0.0\n")
        self.write("frontend/package.json", '{"version": "1.0.2"}\n')
        found = self.statuses()
        self.assertIn("more than one step above", found["frontend"].findings[0])
        self.assertEqual(found["backend"].findings, [])

    def test_sync_file_is_per_component(self):
        self.write("backend/VERSION.txt", "1.9.0\n")
        found = self.statuses()
        self.assertEqual(found["frontend"].findings, [])
        self.assertIn("backend/VERSION.txt does not contain 2.0.0", found["backend"].findings[0])

    def test_version_file_problems(self):
        self.write("docs/VERSION", "frontend=1.0.0\n")
        found = self.statuses()
        self.assertIn("backend", found["backend"].findings[0])
        self.assertEqual(found["backend"].version_text, None)
        self.write("docs/VERSION", "frontend=1.0\nbackend=2.0.0\nextra=1.0.0\n")
        found = self.statuses()
        self.assertTrue(any("MAJOR.MINOR.PATCH" in f for f in found["frontend"].findings))
        self.assertTrue(any("extra" in f for f in found["frontend"].findings + found["backend"].findings))
        self.write("docs/VERSION", "1.0.0\n")
        self.assertTrue(self.statuses()["frontend"].findings)

    def test_tags_are_read_with_their_prefix(self):
        self.write_config(
            '[semver.components.frontend]\npaths = ["frontend"]\n'
            '[semver.components.backend]\npaths = ["backend"]\n'
        )
        self.git("tag", "frontend-v1.0.0")
        self.git("tag", "backend-v1.5.0")
        self.git("tag", "v9.0.0")
        found = self.statuses()
        self.assertEqual(found["frontend"].last_release, "frontend-v1.0.0")
        self.assertEqual(found["backend"].last_version, (2, 0, 0))
        self.assertIn("release commit", found["backend"].last_release)

    def test_cli_prints_every_component_or_one(self):
        self.commit("frontend/app.js", "ui change")
        out = self.run_script("semver.py", "status").stdout
        self.assertIn("Component: frontend", out)
        self.assertIn("Component: backend", out)
        self.assertIn("Version file: docs/VERSION (frontend=1.0.0)", out)
        one = self.run_script("semver.py", "status", "--component", "backend").stdout
        self.assertIn("Component: backend", one)
        self.assertNotIn("Component: frontend", one)
        self.assertEqual(self.run_script("semver.py", "status", "--component", "x").returncode, 1)

    def test_stop_hook_names_the_component(self):
        self.write("docs/VERSION", "frontend=1.0.2\nbackend=2.0.0\n")
        self.write("frontend/package.json", '{"version": "1.0.2"}\n')
        result = self.run_script("check_semver.py", payload={"session_id": "c1"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("frontend: version 1.0.2 is more than one step above", result.stderr)
        self.assertNotIn("backend:", result.stderr)

    def test_session_start_shows_every_component(self):
        self.commit("frontend/app.js", "ui change")
        out = self.run_script("session_start.py", payload={"source": "startup"}).stdout
        self.assertIn("frontend 1.0.0; 1 unreleased commit(s) since", out)
        self.assertIn("backend 2.0.0; 0 unreleased commit(s) since", out)


class StatusCliTest(SemverRepoTest):
    def test_status_output(self):
        self.git("tag", "v0.1.0")
        self.commit("src/app.py", "feature")
        result = self.run_script("semver.py", "status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Version file: docs/VERSION (0.1.0)", result.stdout)
        self.assertIn("Last release: v0.1.0", result.stdout)
        self.assertIn("0.1.1 (patch)", result.stdout)
        self.assertIn("feature", result.stdout)

    def test_module_off(self):
        (self.project / ".claude-harness/config.toml").write_text("version = 1\n")
        result = self.run_script("semver.py", "status")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not enabled", result.stderr)


class StopHookTest(SemverRepoTest):
    def stop(self, session="s1", active=False):
        return self.run_script("check_semver.py", payload={"session_id": session, "stop_hook_active": active})

    def test_silent_when_consistent(self):
        self.git("tag", "v0.1.0")
        result = self.stop()
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_reports_finding_once_per_state(self):
        self.git("tag", "v0.1.0")
        self.write("docs/VERSION", "0.3.0\n")
        first = self.stop()
        self.assertEqual(first.returncode, 2)
        self.assertIn("more than one step above", first.stderr)
        self.assertIn("claude-harness:semver", first.stderr)
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.stop(session="s2").returncode, 2)
        self.write("docs/VERSION", "0.0.1\n")
        self.assertEqual(self.stop().returncode, 2)

    def test_silent_when_off_active_or_no_git(self):
        self.write("docs/VERSION", "bad\n")
        self.assertEqual(self.stop(active=True).returncode, 0)
        (self.project / ".claude-harness/config.toml").write_text("version = 1\n")
        self.assertEqual(self.stop().returncode, 0)
        self.write_config()
        subprocess.run(["rm", "-rf", str(self.project / ".git")], check=True)
        self.assertEqual(self.stop().returncode, 0)

    def test_names_the_subproject(self):
        self.write_config(extra='[projects]\nA = "Plugins/A"\n')
        self.write_config(root=self.project / "Plugins/A")
        result = self.stop()
        self.assertEqual(result.returncode, 2)
        self.assertIn("A (Plugins/A): docs/VERSION does not exist", result.stderr)


class SessionStartTest(SemverRepoTest):
    def untrack_version(self):
        self.git("rm", "-q", "--cached", "docs/VERSION")
        self.git("commit", "-q", "-m", "untrack version")

    def start(self):
        return self.run_script("session_start.py", payload={"source": "startup"}).stdout

    def test_single_project_line(self):
        self.untrack_version()
        self.assertIn("SemVer: docs/VERSION (0.1.0; no release yet); rules in skill claude-harness:semver", self.start())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "track version")
        self.git("tag", "v0.1.0")
        self.commit("src/app.py", "feature")
        self.assertIn("SemVer: docs/VERSION (0.1.0; 1 unreleased commit(s) since v0.1.0)", self.start())

    def test_module_off_has_no_line(self):
        (self.project / ".claude-harness/config.toml").write_text("version = 1\n")
        self.assertNotIn("SemVer", self.start())

    def test_subproject_line(self):
        self.write_config(extra='[projects]\nA = "Plugins/A"\n')
        self.write_config(root=self.project / "Plugins/A")
        self.write("docs/VERSION", "2.0.0\n", root=self.project / "Plugins/A")
        out = self.start()
        self.assertIn("semver Plugins/A/docs/VERSION (2.0.0; no release yet)", out)
        self.assertEqual(out.count("claude-harness:semver"), 1)


if __name__ == "__main__":
    unittest.main()
