"""Mirrors tests/precheck.test.ts."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import pytest

from agent_publish.precheck import PrecheckError, precheck


def _git(args: list[str], cwd: str) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr}")
    return (r.stdout or "").strip()


def _setup_repo(*, tag_name: str | None = None, dirty: bool = False, tag_at_first: bool = False) -> str:
    d = tempfile.mkdtemp(prefix="ap-pre-")
    _git(["init", "-b", "main"], d)
    _git(["config", "user.email", "test@example.com"], d)
    _git(["config", "user.name", "Test"], d)
    Path(d, "README.md").write_text("# x\n", encoding="utf-8")
    _git(["add", "."], d)
    _git(["commit", "-m", "initial"], d)
    if tag_at_first and tag_name:
        _git(["tag", "-a", tag_name, "-m", tag_name], d)
        Path(d, "README.md").write_text("# x v2\n", encoding="utf-8")
        _git(["add", "."], d)
        _git(["commit", "-m", "second"], d)
    elif tag_name:
        _git(["tag", "-a", tag_name, "-m", tag_name], d)
    if dirty:
        Path(d, "README.md").write_text("# dirty\n", encoding="utf-8")
    return d


def test_passes_clean_and_matching_tag():
    d = _setup_repo(tag_name="v0.1.0")
    precheck(d, "0.1.0")  # must not raise


def test_rejects_dirty_tree():
    d = _setup_repo(tag_name="v0.1.0", dirty=True)
    with pytest.raises(PrecheckError, match="dirty"):
        precheck(d, "0.1.0")


def test_rejects_missing_tag():
    d = _setup_repo()
    with pytest.raises(PrecheckError, match=r"v0\.1\.0"):
        precheck(d, "0.1.0")


def test_rejects_head_does_not_match_tag():
    d = _setup_repo(tag_name="v0.1.0", tag_at_first=True)
    with pytest.raises(PrecheckError):
        precheck(d, "0.1.0")


def test_honors_from_tag_override():
    d = _setup_repo(tag_name="release-0.1.0")
    precheck(d, "0.1.0", from_tag="release-0.1.0")  # must not raise
