"""Quickstart: build a release manifest and print canonical JCS bytes.

Runs entirely offline. The npm adapter is invoked with a stubbed ``SpawnFn``
so neither network calls nor a real ``npm`` binary are needed.

Run:
    python examples/quickstart.py
"""

from __future__ import annotations

from datetime import datetime, timezone

from agent_publish import (
    GithubReleaseRegistry,
    NpmRegistry,
    PackageSpec,
    PublishConfig,
    build_manifest,
    canonical_manifest_bytes,
)
from agent_publish.registries.npm import (
    NpmPublishOpts,
    SpawnResult,
    npm_publish,
)


def fake_spawn(cmd, args, env):
    """Stand in for the real `npm` binary; never touches the network."""
    if cmd == "npm" and args[:1] == ["publish"]:
        return SpawnResult(stdout="+ agent-id@0.1.0\n", stderr="", code=0)
    if cmd == "npm" and args[:1] == ["view"]:
        return SpawnResult(
            stdout='"sha512-Ki1ScEwgQ8K0bV2W9k7CWnHFq2x8K3T8sZ3X7K0Ld5g="\n',
            stderr="",
            code=0,
        )
    return SpawnResult(stdout="", stderr="unexpected", code=1)


cfg = PublishConfig(
    version=1,
    package=PackageSpec(name="agent-id", language="typescript-bun"),
    registries=[
        NpmRegistry(kind="npm", package="agent-id", provenance=True, trusted_publisher=True),
        GithubReleaseRegistry(
            kind="github-release", repo="p-vbordei/agent-id", draft=False, prerelease=False
        ),
    ],
)

npm_result = npm_publish(
    NpmPublishOpts(
        cwd=".",
        package_name="agent-id",
        version="0.1.0",
        provenance=True,
        trusted_publisher=True,
        dry_run=False,
        spawn=fake_spawn,
        env={},
    )
)

manifest = build_manifest(
    cfg,
    version="0.1.0",
    tagged_at=datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
    results=[npm_result],
)

print(canonical_manifest_bytes(manifest).decode("utf-8"))
