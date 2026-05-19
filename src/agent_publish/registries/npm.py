"""npm publish adapter (mirrors src/registries/npm.ts).

Network/CLI invocation is delegated to a `SpawnFn` callable so that tests can
stub out `npm` without ever running it.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from typing import Callable, Mapping

from ..manifest import RegistryResult


class RegistryError(Exception):
    """A registry publish call failed."""

    def __init__(self, registry: str, message: str):
        super().__init__(f"[{registry}] {message}")
        self.registry = registry


@dataclass
class SpawnResult:
    stdout: str
    stderr: str
    code: int


SpawnFn = Callable[[str, list[str], Mapping[str, str | None]], SpawnResult]


@dataclass
class NpmPublishOpts:
    cwd: str
    package_name: str
    version: str
    provenance: bool
    trusted_publisher: bool
    dry_run: bool
    spawn: SpawnFn
    env: Mapping[str, str | None]


def npm_publish(opts: NpmPublishOpts) -> RegistryResult:
    args: list[str] = ["publish"]
    if opts.provenance:
        args.append("--provenance")
    if opts.dry_run:
        args.append("--dry-run")
    args.extend(["--access", "public"])

    tmp_dir: str | None = None
    try:
        if not opts.trusted_publisher:
            token = opts.env.get("NPM_TOKEN") if opts.env else None
            if not token:
                raise RegistryError(
                    "npm", "NPM_TOKEN required when trusted_publisher: false"
                )
            tmp_dir = tempfile.mkdtemp(prefix="agent-publish-npmrc-")
            userconfig = os.path.join(tmp_dir, ".npmrc")
            with open(userconfig, "w", encoding="utf-8") as f:
                f.write(f"//registry.npmjs.org/:_authToken={token}\n")
            os.chmod(userconfig, 0o600)
            args.extend(["--userconfig", userconfig])

        r = opts.spawn("npm", args, opts.env)
        if r.code != 0:
            tail = (r.stderr or r.stdout).strip()[-500:]
            raise RegistryError("npm", f"npm publish exited {r.code}: {tail}")

        if opts.dry_run:
            return RegistryResult(
                name="npm",
                package=opts.package_name,
                version=opts.version,
                provenance=opts.provenance,
            )

        view = opts.spawn(
            "npm",
            ["view", f"{opts.package_name}@{opts.version}", "dist.integrity", "--json"],
            opts.env,
        )
        integrity = ""
        if view.code == 0 and view.stdout.strip():
            try:
                parsed = json.loads(view.stdout.strip())
                if isinstance(parsed, str):
                    integrity = parsed
            except json.JSONDecodeError:
                pass  # tolerate; sha256 stays empty

        return RegistryResult(
            name="npm",
            package=opts.package_name,
            version=opts.version,
            url=f"https://www.npmjs.com/package/{opts.package_name}/v/{opts.version}",
            sha256=integrity,
            provenance=opts.provenance,
        )
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)
