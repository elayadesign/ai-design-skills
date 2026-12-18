"""Tests for scripts/validate_plugins.py. Run with: python -m unittest discover tests"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from validate_plugins import main, validate_repository  # noqa: E402


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


class ValidatePluginsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        skill = self.root / "skills" / "my-skill"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: Does things.\n---\n",
            encoding="utf-8",
        )
        write_json(
            self.root / ".claude-plugin" / "plugin.json",
            {"name": "my-skills", "version": "1.0.0"},
        )
        write_json(
            self.root / ".claude-plugin" / "marketplace.json",
            {
                "name": "my-skills",
                "owner": {"name": "owner"},
                "plugins": [{"name": "my-skills", "source": "./"}],
            },
        )
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "my-skills", "version": "1.0.0", "skills": "./skills/"},
        )
        write_json(
            self.root / ".agents" / "plugins" / "marketplace.json",
            {
                "name": "my-skills",
                "plugins": [
                    {
                        "name": "my-skills",
                        "source": {"source": "local", "path": "./"},
                    }
                ],
            },
        )

    def tearDown(self):
        self._tmp.cleanup()

    def assertProblem(self, fragment):
        problems = validate_repository(self.root)
        self.assertTrue(
            any(fragment in problem for problem in problems),
            f"expected a problem containing {fragment!r}, got {problems}",
        )

    def test_valid_repository_has_no_problems(self):
        self.assertEqual(validate_repository(self.root), [])
        self.assertEqual(main(["prog", str(self.root)]), 0)

    def test_missing_codex_manifest(self):
        (self.root / ".codex-plugin" / "plugin.json").unlink()
        self.assertProblem("file not found")

    def test_invalid_json(self):
        (self.root / ".claude-plugin" / "marketplace.json").write_text(
            "{not json", encoding="utf-8"
        )
        self.assertProblem("invalid JSON")

    def test_marketplace_without_matching_plugin_entry(self):
        write_json(
            self.root / ".claude-plugin" / "marketplace.json",
            {
                "name": "my-skills",
                "owner": {"name": "owner"},
                "plugins": [{"name": "other-plugin", "source": "./"}],
            },
        )
        self.assertProblem("no plugin entry named 'my-skills'")

    def test_marketplace_source_must_be_repository_root(self):
        write_json(
            self.root / ".claude-plugin" / "marketplace.json",
            {
                "name": "my-skills",
                "owner": {"name": "owner"},
                "plugins": [{"name": "my-skills", "source": "./skills"}],
            },
        )
        self.assertProblem("plugin source must be './'")

    def test_claude_marketplace_requires_owner_name(self):
        write_json(
            self.root / ".claude-plugin" / "marketplace.json",
            {
                "name": "my-skills",
                "owner": {},
                "plugins": [{"name": "my-skills", "source": "./"}],
            },
        )
        self.assertProblem("'owner.name' is required")

    def test_codex_plugin_requires_skills_field(self):
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "my-skills", "version": "1.0.0"},
        )
        self.assertProblem("'skills' is required")

    def test_codex_skills_path_must_exist(self):
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "my-skills", "version": "1.0.0", "skills": "./missing/"},
        )
        self.assertProblem("does not exist")

    def test_codex_skills_path_must_expose_every_skill(self):
        other = self.root / "other-skills" / "other-skill"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("---\nname: other-skill\n---\n", encoding="utf-8")
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "my-skills", "version": "1.0.0", "skills": "./other-skills/"},
        )
        self.assertProblem("does not expose: my-skill")

    def test_codex_marketplace_source_must_be_local_root(self):
        write_json(
            self.root / ".agents" / "plugins" / "marketplace.json",
            {
                "name": "my-skills",
                "plugins": [
                    {
                        "name": "my-skills",
                        "source": {"source": "local", "path": "./skills"},
                    }
                ],
            },
        )
        self.assertProblem("source must be")

    def test_plugin_name_must_match_between_hosts(self):
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "other-name", "version": "1.0.0", "skills": "./skills/"},
        )
        self.assertProblem("plugin name differs between hosts")

    def test_plugin_version_must_match_between_hosts(self):
        write_json(
            self.root / ".codex-plugin" / "plugin.json",
            {"name": "my-skills", "version": "2.0.0", "skills": "./skills/"},
        )
        self.assertProblem("plugin version differs between hosts")

    def test_marketplace_entry_version_must_match_plugin_version(self):
        write_json(
            self.root / ".claude-plugin" / "marketplace.json",
            {
                "name": "my-skills",
                "owner": {"name": "owner"},
                "plugins": [
                    {"name": "my-skills", "source": "./", "version": "0.9.0"}
                ],
            },
        )
        self.assertProblem("does not match plugin version")

    def test_repository_without_skills(self):
        for skill in (self.root / "skills").iterdir():
            (skill / "SKILL.md").unlink()
        self.assertProblem("no skills/<name>/SKILL.md found")

    def test_missing_root_fails(self):
        self.assertEqual(main(["prog", str(self.root / "nope")]), 1)


if __name__ == "__main__":
    unittest.main()
