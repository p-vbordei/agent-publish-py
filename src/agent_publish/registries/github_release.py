"""github-release adapter (mirrors src/registries/github-release.ts)."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from typing import Mapping

from ..manifest import RegistryResult
from .npm import RegistryError, SpawnFn

_URL_RE = re.compile(r"https://github\.com/[^\s]+")


@dataclass
class GithubReleaseOpts:
    repo: str
    version: str
    notes: str
    draft: bool
    prerelease: bool
    dry_run: bool
    spawn: SpawnFn
    env: Mapping[str, str | None]
    cwd: str


def github_release(opts: GithubReleaseOpts) -> RegistryResult:
    tag = f"v{opts.version}"
    if opts.dry_run:
        return RegistryResult(
            name="github-release",
            url=f"https://github.com/{opts.repo}/releases/tag/{tag}",
        )
    tmp_dir = tempfile.mkdtemp(prefix="agent-publish-notes-")
    notes_path = os.path.join(tmp_dir, "notes.md")
    try:
        with open(notes_path, "w", encoding="utf-8") as f:
            f.write(opts.notes)
        args = [
            "release",
            "create",
            tag,
            "--repo",
            opts.repo,
            "--title",
            tag,
            "--notes-file",
            notes_path,
        ]
        if opts.draft:
            args.append("--draft")
        if opts.prerelease:
            args.append("--prerelease")
        r = opts.spawn("gh", args, opts.env)
        if r.code != 0:
            tail = (r.stderr or r.stdout).strip()[-500:]
            raise RegistryError(
                "github-release", f"gh release create exited {r.code}: {tail}"
            )
        match = _URL_RE.search(r.stdout)
        url = match.group(0) if match else f"https://github.com/{opts.repo}/releases/tag/{tag}"
        return RegistryResult(name="github-release", url=url)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
