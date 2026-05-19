"""Detect a package's semver version from package.json (mirrors src/version.ts)."""

from __future__ import annotations

import json
import re
from pathlib import Path


class VersionError(Exception):
    """Raised when the version cannot be detected."""


_SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[\w.-]+)?(?:\+[\w.-]+)?$"
)


def detect_version(repo_dir: str) -> str:
    pkg_path = Path(repo_dir) / "package.json"
    try:
        text = pkg_path.read_text(encoding="utf-8")
    except OSError as err:
        raise VersionError(f"cannot read or parse {pkg_path}: {err}") from err
    try:
        pkg = json.loads(text)
    except json.JSONDecodeError as err:
        raise VersionError(f"cannot read or parse {pkg_path}: {err}") from err
    v = pkg.get("version") if isinstance(pkg, dict) else None
    if not isinstance(v, str):
        raise VersionError('package.json missing string "version" field')
    if not _SEMVER.match(v):
        raise VersionError(f'package.json version "{v}" is not valid semver')
    return v
