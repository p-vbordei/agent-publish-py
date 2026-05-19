"""Mirrors tests/cli.test.ts."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def _run_cli(args, cwd, extra_env=None):
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    r = subprocess.run(
        [sys.executable, "-m", "agent_publish.cli", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return r


def _setup_fixture(version="0.2.0"):
    d = tempfile.mkdtemp(prefix="ap-cli-")
    Path(d, "package.json").write_text(
        json.dumps({"name": "agent-id", "version": version}), encoding="utf-8"
    )
    Path(d, "CHANGELOG.md").write_text(
        f"# Changelog\n\n## [{version}] - 2026-04-27\n\n### Added\n- the thing\n",
        encoding="utf-8",
    )
    Path(d, "publish.yaml").write_text(
        """version: 1
package:
  name: agent-id
  language: typescript-bun
registries:
  - kind: npm
    package: agent-id
  - kind: github-release
    repo: p-vbordei/agent-id
""",
        encoding="utf-8",
    )
    return d


def test_manifest_prints_valid_json():
    d = _setup_fixture()
    r = _run_cli(["manifest"], d)
    assert r.returncode == 0, r.stderr
    m = json.loads(r.stdout)
    assert m["schema"] == "agent-publish/release-manifest/v1"
    assert m["version"] == "0.2.0"
    assert m["repo"] == "p-vbordei/agent-id"
    assert len(m["registries"]) == 2


def test_exits_1_on_missing_publish_yaml():
    d = tempfile.mkdtemp(prefix="ap-cli-")
    r = _run_cli(["manifest"], d)
    assert r.returncode == 1


def test_exits_1_when_changelog_missing_version():
    d = _setup_fixture("0.2.0")
    Path(d, "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n", encoding="utf-8")
    r = _run_cli(["manifest"], d)
    assert r.returncode == 1
    assert "0.2.0" in r.stderr


def test_exits_64_on_missing_command():
    d = _setup_fixture()
    r = _run_cli([], d)
    assert r.returncode == 64
