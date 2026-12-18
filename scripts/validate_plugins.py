#!/usr/bin/env python3
"""Validate the Claude Code and Codex plugin manifests in this repository.

The skills under skills/ are exposed as a plugin for both hosts:

  - Claude Code: .claude-plugin/plugin.json + .claude-plugin/marketplace.json
  - Codex: .codex-plugin/plugin.json + .agents/plugins/marketplace.json

The checks cover JSON syntax, required fields, plugin/marketplace name
agreement, that both marketplaces point at the repository root, and that every
skills/<name>/SKILL.md is reachable through the declared skills path.

Usage:
    python scripts/validate_plugins.py [repo_root]

Exits with status 1 if any problem is found, 0 otherwise.
"""

import json
import sys
from pathlib import Path


def load_json(path):
    """Return (data, error). Exactly one of them is None."""
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, f"{path}: file not found"
    except json.JSONDecodeError as exc:
        return None, f"{path}: invalid JSON: {exc}"


def is_root_path(value):
    return value in (".", "./")


def skill_names(root):
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        p.name for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
    )


def check_skill_paths(root, value, label):
    """Validate a plugin.json 'skills' value and return the skill names it exposes."""
    problems = []
    entries = value if isinstance(value, list) else [value]
    exposed = set()
    for entry in entries:
        if not isinstance(entry, str) or not entry:
            problems.append(f"{label}: 'skills' entries must be non-empty strings")
            continue
        if not is_root_path(entry) and not entry.startswith("./"):
            problems.append(f"{label}: skills path '{entry}' must start with './'")
            continue
        target = (root / entry).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            problems.append(f"{label}: skills path '{entry}' escapes the repository")
            continue
        if not target.is_dir():
            problems.append(f"{label}: skills path '{entry}' does not exist")
            continue
        if (target / "SKILL.md").is_file():
            exposed.add(target.name)
        else:
            exposed.update(
                child.name
                for child in target.iterdir()
                if child.is_dir() and (child / "SKILL.md").is_file()
            )
    return problems, exposed


def check_marketplace(root, marketplace, plugin_name, label, plugin_version):
    """Validate fields shared by both marketplace formats."""
    problems = []
    if not isinstance(marketplace, dict):
        return [f"{label}: must be a JSON object"]
    if not isinstance(marketplace.get("name"), str) or not marketplace["name"].strip():
        problems.append(f"{label}: 'name' is required")
    entries = marketplace.get("plugins")
    if not isinstance(entries, list) or not entries:
        problems.append(f"{label}: 'plugins' must be a non-empty list")
        return problems
    matches = [e for e in entries if isinstance(e, dict) and e.get("name") == plugin_name]
    if not matches:
        problems.append(f"{label}: no plugin entry named '{plugin_name}'")
        return problems
    entry = matches[0]
    if entry.get("version") and plugin_version and entry["version"] != plugin_version:
        problems.append(
            f"{label}: version '{entry['version']}' does not match plugin version "
            f"'{plugin_version}'"
        )
    return problems


def validate_claude(root):
    problems = []
    plugin_file = root / ".claude-plugin" / "plugin.json"
    marketplace_file = root / ".claude-plugin" / "marketplace.json"
    plugin, error = load_json(plugin_file)
    if error:
        problems.append(error)
    marketplace, error = load_json(marketplace_file)
    if error:
        problems.append(error)

    expected = skill_names(root)
    if not expected:
        problems.append("skills/: no skills/<name>/SKILL.md found")

    plugin_name = None
    plugin_version = None
    if isinstance(plugin, dict):
        plugin_name = plugin.get("name")
        plugin_version = plugin.get("version")
        if not isinstance(plugin_name, str) or not plugin_name.strip():
            problems.append(".claude-plugin/plugin.json: 'name' is required")
            plugin_name = None
        if "skills" in plugin:
            path_problems, _ = check_skill_paths(
                root, plugin["skills"], ".claude-plugin/plugin.json"
            )
            problems += path_problems
        # skills/ at the plugin root is always scanned, so every skill is exposed
    elif plugin is not None:
        problems.append(".claude-plugin/plugin.json: must be a JSON object")

    if isinstance(marketplace, dict):
        if not isinstance(marketplace.get("owner"), dict) or not (
            isinstance(marketplace["owner"].get("name"), str)
            and marketplace["owner"]["name"].strip()
        ):
            problems.append(".claude-plugin/marketplace.json: 'owner.name' is required")
        if plugin_name:
            problems += check_marketplace(
                root,
                marketplace,
                plugin_name,
                ".claude-plugin/marketplace.json",
                plugin_version,
            )
            entries = marketplace.get("plugins") or []
            entry = next(
                (
                    e
                    for e in entries
                    if isinstance(e, dict) and e.get("name") == plugin_name
                ),
                None,
            )
            if entry is not None and not is_root_path(entry.get("source")):
                problems.append(
                    ".claude-plugin/marketplace.json: plugin source must be './' "
                    "so the repository root is the plugin"
                )
    elif marketplace is not None:
        problems.append(".claude-plugin/marketplace.json: must be a JSON object")

    return problems, plugin_name, plugin_version


def validate_codex(root):
    problems = []
    plugin_file = root / ".codex-plugin" / "plugin.json"
    marketplace_file = root / ".agents" / "plugins" / "marketplace.json"
    plugin, error = load_json(plugin_file)
    if error:
        problems.append(error)
    marketplace, error = load_json(marketplace_file)
    if error:
        problems.append(error)

    expected = skill_names(root)
    if not expected:
        problems.append("skills/: no skills/<name>/SKILL.md found")

    plugin_name = None
    plugin_version = None
    if isinstance(plugin, dict):
        plugin_name = plugin.get("name")
        plugin_version = plugin.get("version")
        if not isinstance(plugin_name, str) or not plugin_name.strip():
            problems.append(".codex-plugin/plugin.json: 'name' is required")
            plugin_name = None
        if "skills" not in plugin:
            problems.append(".codex-plugin/plugin.json: 'skills' is required")
        else:
            path_problems, exposed = check_skill_paths(
                root, plugin["skills"], ".codex-plugin/plugin.json"
            )
            problems += path_problems
            missing = [name for name in expected if name not in exposed]
            if missing:
                problems.append(
                    ".codex-plugin/plugin.json: skills path does not expose: "
                    + ", ".join(missing)
                )
    elif plugin is not None:
        problems.append(".codex-plugin/plugin.json: must be a JSON object")

    if isinstance(marketplace, dict):
        if plugin_name:
            problems += check_marketplace(
                root,
                marketplace,
                plugin_name,
                ".agents/plugins/marketplace.json",
                plugin_version,
            )
            entries = marketplace.get("plugins") or []
            entry = next(
                (
                    e
                    for e in entries
                    if isinstance(e, dict) and e.get("name") == plugin_name
                ),
                None,
            )
            if entry is not None:
                source = entry.get("source")
                if not (
                    isinstance(source, dict)
                    and source.get("source") == "local"
                    and is_root_path(source.get("path"))
                ):
                    problems.append(
                        ".agents/plugins/marketplace.json: plugin source must be "
                        "{'source': 'local', 'path': './'}"
                    )
    elif marketplace is not None:
        problems.append(".agents/plugins/marketplace.json: must be a JSON object")

    return problems, plugin_name, plugin_version


def validate_repository(root):
    root = Path(root)
    problems = []
    claude_problems, claude_name, claude_version = validate_claude(root)
    codex_problems, codex_name, codex_version = validate_codex(root)
    problems += claude_problems + codex_problems

    if claude_name and codex_name and claude_name != codex_name:
        problems.append(
            f"plugin name differs between hosts: '{claude_name}' (Claude Code) "
            f"vs '{codex_name}' (Codex)"
        )
    if claude_version and codex_version and claude_version != codex_version:
        problems.append(
            f"plugin version differs between hosts: '{claude_version}' (Claude Code) "
            f"vs '{codex_version}' (Codex)"
        )
    return problems


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    if not root.is_dir():
        print(f"{root}: folder not found")
        return 1

    problems = validate_repository(root)
    for problem in problems:
        print(problem)
    if problems:
        print(f"Plugin manifests: {len(problems)} problem(s) found.")
        return 1
    print("Plugin manifests: Claude Code and Codex manifests are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
