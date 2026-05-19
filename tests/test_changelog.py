"""Mirrors tests/changelog.test.ts."""

from __future__ import annotations

import pytest

from agent_publish.changelog import ChangelogError, extract_section

MD = """# Changelog

## [Unreleased]

## [0.2.0] - 2026-04-25

### Added
- thing one
- thing two

### Fixed
- bug

## [0.1.0] - 2026-04-20

### Added
- initial
"""


def test_extracts_requested_version():
    out = extract_section(MD, "0.2.0")
    assert "### Added" in out
    assert "thing one" in out
    assert "### Fixed" in out
    assert "## [0.1.0]" not in out
    assert "initial" not in out


def test_extracts_last_section():
    out = extract_section(MD, "0.1.0")
    assert "initial" in out
    assert "thing one" not in out


def test_throws_when_missing():
    with pytest.raises(ChangelogError):
        extract_section(MD, "0.9.9")


def test_no_date_suffix():
    md = "## [1.0.0]\n\n### Added\n- thing\n"
    assert "thing" in extract_section(md, "1.0.0")


def test_returns_trimmed():
    out = extract_section(MD, "0.2.0")
    assert not out.startswith(" ")
    assert not out.endswith(" ")
    assert not out.startswith("\n")
    assert not out.endswith("\n")
