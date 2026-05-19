"""Extract a single version's notes from CHANGELOG.md (mirrors src/changelog.ts)."""

from __future__ import annotations

import re


class ChangelogError(Exception):
    """Raised when the requested version section is missing."""


def extract_section(content: str, version: str) -> str:
    escaped = re.escape(version)
    # Match "## [<version>]" optionally followed by metadata, then capture content
    # until the next "## [" heading at line start, or EOF.
    pattern = re.compile(
        rf"^## \[{escaped}\][^\n]*\n([\s\S]*?)(?=^## \[|\Z)",
        re.MULTILINE,
    )
    match = pattern.search(content)
    if not match:
        raise ChangelogError(f"version {version} not found in CHANGELOG.md")
    return match.group(1).strip()
