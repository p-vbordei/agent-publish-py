"""C3 — partial-failure manifest includes successful registries only."""

from __future__ import annotations

from datetime import datetime, timezone

from agent_publish.config import (
    GithubReleaseRegistry,
    NpmRegistry,
    PackageSpec,
    PublishConfig,
)
from agent_publish.manifest import RegistryResult, build_manifest


def test_c3_partial_failure_manifest_only_includes_successes():
    cfg = PublishConfig(
        version=1,
        package=PackageSpec(name="x", language="typescript-bun"),
        registries=[
            NpmRegistry(kind="npm", package="x", provenance=True, trusted_publisher=True),
            GithubReleaseRegistry(
                kind="github-release", repo="o/r", draft=False, prerelease=False
            ),
        ],
    )
    partial_results = [
        RegistryResult(
            name="npm",
            package="x",
            version="1.0.0",
            url="https://www.npmjs.com/package/x/v/1.0.0",
            sha256="sha512-abc==",
            provenance=True,
        )
    ]
    m = build_manifest(
        cfg,
        version="1.0.0",
        tagged_at=datetime(2026, 4, 27, 12, 0, 0, tzinfo=timezone.utc),
        results=partial_results,
    )
    assert len(m.registries) == 1
    assert m.registries[0].name == "npm"
    assert not any(r.name == "github-release" for r in m.registries)
