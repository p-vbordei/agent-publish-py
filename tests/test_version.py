"""Mirrors tests/version.test.ts."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from agent_publish.version import VersionError, detect_version


def _write_pkg(pkg) -> str:
    d = tempfile.mkdtemp(prefix="ap-ver-")
    content = pkg if isinstance(pkg, str) else json.dumps(pkg)
    Path(d, "package.json").write_text(content, encoding="utf-8")
    return d


def test_reads_valid_semver():
    d = _write_pkg({"name": "x", "version": "1.2.3"})
    assert detect_version(d) == "1.2.3"


def test_reads_prerelease():
    d = _write_pkg({"name": "x", "version": "1.2.3-rc.1"})
    assert detect_version(d) == "1.2.3-rc.1"


def test_rejects_missing_version():
    d = _write_pkg({"name": "x"})
    with pytest.raises(VersionError):
        detect_version(d)


def test_rejects_non_semver():
    d = _write_pkg({"name": "x", "version": "banana"})
    with pytest.raises(VersionError, match="semver"):
        detect_version(d)


def test_rejects_malformed_json():
    d = _write_pkg("{not json")
    with pytest.raises(VersionError):
        detect_version(d)


def test_rejects_missing_package_json():
    d = tempfile.mkdtemp(prefix="ap-ver-")
    with pytest.raises(VersionError):
        detect_version(d)
