"""C1 — manifest output is byte-identical for the same inputs (modulo tagged_at)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def _run(cwd: str):
    return subprocess.run(
        [sys.executable, "-m", "agent_publish.cli", "manifest"],
        cwd=cwd,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )


def _setup():
    d = tempfile.mkdtemp(prefix="c1-")
    Path(d, "package.json").write_text(
        json.dumps({"name": "agent-id", "version": "0.2.0"}), encoding="utf-8"
    )
    Path(d, "CHANGELOG.md").write_text(
        "# Changelog\n\n## [0.2.0] - 2026-04-27\n\n### Added\n- thing\n",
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


def _strip(json_text: str) -> str:
    return re.sub(r'"tagged_at": "[^"]+"', '"tagged_at": "<elided>"', json_text)


def test_c1_manifest_byte_identical():
    d = _setup()
    a = _run(d)
    b = _run(d)
    assert a.returncode == 0
    assert b.returncode == 0
    assert _strip(a.stdout) == _strip(b.stdout)
