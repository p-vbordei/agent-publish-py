"""Verify clean tree + HEAD matches tag (mirrors src/precheck.ts)."""

from __future__ import annotations

import subprocess


class PrecheckError(Exception):
    """Raised when the repo is not in a publishable state."""


def _git(args: list[str], cwd: str) -> tuple[str, int]:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    return (proc.stdout or "").strip(), proc.returncode


def precheck(cwd: str, version: str, *, from_tag: str | None = None) -> None:
    status_out, status_code = _git(["status", "--porcelain"], cwd)
    if status_code != 0:
        raise PrecheckError(f"not a git repository at {cwd}")
    if len(status_out) > 0:
        raise PrecheckError("working tree is dirty; commit or stash before publishing")
    expected_tag = from_tag if from_tag is not None else f"v{version}"
    tag_sha, tag_code = _git(["rev-list", "-n", "1", expected_tag], cwd)
    if tag_code != 0:
        raise PrecheckError(f"tag {expected_tag} not found")
    head_sha, _ = _git(["rev-parse", "HEAD"], cwd)
    if tag_sha != head_sha:
        raise PrecheckError(
            f"HEAD ({head_sha[:7]}) does not match tag {expected_tag} ({tag_sha[:7]})"
        )
