"""CLI entry point (mirrors src/index.ts).

Implemented with stdlib argparse rather than typer to keep zero-overhead startup
and a single deps-free `agent-publish` console_script.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from .changelog import ChangelogError, extract_section
from .config import (
    GithubReleaseRegistry,
    NpmRegistry,
    PublishConfigError,
    load_publish_config,
)
from .manifest import RegistryResult, build_manifest, empty_results_for
from .precheck import PrecheckError, precheck
from .registries.github_release import GithubReleaseOpts, github_release
from .registries.npm import NpmPublishOpts, SpawnResult, npm_publish


def _usage() -> None:
    print("Usage: agent-publish <publish|manifest> [args]", file=sys.stderr)
    sys.exit(64)


def _real_spawn(cmd: str, args: list[str], env: Mapping[str, str | None]) -> SpawnResult:
    env_clean = {k: v for k, v in env.items() if v is not None} if env else None
    proc = subprocess.run(
        [cmd, *args],
        env=env_clean,
        capture_output=True,
        text=True,
        check=False,
    )
    return SpawnResult(
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
        code=proc.returncode if proc.returncode is not None else -1,
    )


def _cmd_manifest(cwd: str) -> int:
    cfg_path = os.path.join(cwd, "publish.yaml")
    try:
        cfg = load_publish_config(cfg_path)
    except PublishConfigError as err:
        print(str(err), file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"publish.yaml not found at {cfg_path}", file=sys.stderr)
        return 1

    from .version import VersionError, detect_version

    try:
        version = detect_version(cwd)
        ch_path = os.path.join(cwd, "CHANGELOG.md")
        try:
            ch_text = Path(ch_path).read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"CHANGELOG.md not found at {ch_path}", file=sys.stderr)
            return 1
        extract_section(ch_text, version)  # validate presence; do not print
        manifest = build_manifest(
            cfg,
            version=version,
            tagged_at=datetime.now(timezone.utc),
            results=empty_results_for(cfg),
        )
        print(json.dumps(manifest.to_dict(), indent=2))
        return 0
    except (VersionError, ChangelogError) as err:
        print(str(err), file=sys.stderr)
        return 1


def _cmd_publish(cwd: str, argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    from_tag: str | None = None
    if "--from-tag" in argv:
        idx = argv.index("--from-tag")
        if idx + 1 < len(argv):
            from_tag = argv[idx + 1]

    cfg_path = os.path.join(cwd, "publish.yaml")
    try:
        cfg = load_publish_config(cfg_path)
    except PublishConfigError as err:
        print(str(err), file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"publish.yaml not found at {cfg_path}", file=sys.stderr)
        return 1

    from .version import VersionError, detect_version

    try:
        version = detect_version(cwd)
        ch_text = Path(cwd, "CHANGELOG.md").read_text(encoding="utf-8")
        notes = extract_section(ch_text, version)
        precheck(cwd, version, from_tag=from_tag)
    except (VersionError, ChangelogError, PrecheckError, FileNotFoundError) as err:
        print(str(err), file=sys.stderr)
        return 2

    env = dict(os.environ)
    results: list[RegistryResult] = []
    failed = False
    for reg in cfg.registries:
        try:
            if isinstance(reg, NpmRegistry):
                results.append(
                    npm_publish(
                        NpmPublishOpts(
                            cwd=cwd,
                            package_name=reg.package or cfg.package.name,
                            version=version,
                            provenance=reg.provenance,
                            trusted_publisher=reg.trusted_publisher,
                            dry_run=dry_run,
                            spawn=_real_spawn,
                            env=env,
                        )
                    )
                )
            elif isinstance(reg, GithubReleaseRegistry):
                results.append(
                    github_release(
                        GithubReleaseOpts(
                            repo=reg.repo,
                            version=version,
                            notes=notes,
                            draft=reg.draft,
                            prerelease=reg.prerelease,
                            dry_run=dry_run,
                            spawn=_real_spawn,
                            env=env,
                            cwd=cwd,
                        )
                    )
                )
        except Exception as err:  # noqa: BLE001 - mirror TS catch-all
            failed = True
            print(str(err), file=sys.stderr)

    manifest = build_manifest(
        cfg,
        version=version,
        tagged_at=datetime.now(timezone.utc),
        results=results,
    )
    print(json.dumps(manifest.to_dict(), indent=2))
    return 3 if failed else 0


def app(argv: list[str] | None = None) -> int:
    args = list(argv) if argv is not None else sys.argv[1:]
    if not args:
        _usage()
    cmd = args[0]
    cwd = os.getcwd()
    if cmd == "manifest":
        code = _cmd_manifest(cwd)
    elif cmd == "publish":
        code = _cmd_publish(cwd, args[1:])
    else:
        _usage()
        return 64  # unreachable; _usage exits
    sys.exit(code)


if __name__ == "__main__":  # pragma: no cover
    app()
