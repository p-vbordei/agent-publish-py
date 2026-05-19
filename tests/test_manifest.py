"""Mirrors tests/manifest.test.ts."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from agent_publish.config import (
    GithubReleaseRegistry,
    NpmRegistry,
    PackageSpec,
    PublishConfig,
)
from agent_publish.manifest import (
    build_manifest,
    canonical_manifest_bytes,
    empty_results_for,
)

CFG = PublishConfig(
    version=1,
    package=PackageSpec(name="agent-id", language="typescript-bun"),
    registries=[
        NpmRegistry(kind="npm", package="agent-id", provenance=True, trusted_publisher=True),
        GithubReleaseRegistry(
            kind="github-release", repo="p-vbordei/agent-id", draft=False, prerelease=False
        ),
    ],
)


def test_produces_v1_schema_shape():
    m = build_manifest(
        CFG,
        version="0.2.0",
        tagged_at=datetime(2026, 4, 27, 12, 0, 0, tzinfo=timezone.utc),
        results=empty_results_for(CFG),
    )
    assert m.schema == "agent-publish/release-manifest/v1"
    assert m.version == "0.2.0"
    assert m.repo == "p-vbordei/agent-id"
    assert m.tagged_at == "2026-04-27T12:00:00.000Z"
    assert len(m.registries) == 2


def test_includes_provenance_flag_for_npm():
    m = build_manifest(
        CFG,
        version="0.2.0",
        tagged_at=datetime.now(timezone.utc),
        results=empty_results_for(CFG),
    )
    npm = next(r for r in m.registries if r.name == "npm")
    assert npm.provenance is True
    assert npm.package == "agent-id"


def test_infers_repo_unknown_for_npm_only():
    cfg_npm_only = PublishConfig(
        version=1,
        package=CFG.package,
        registries=[NpmRegistry(kind="npm", package=None, provenance=True, trusted_publisher=True)],
    )
    m = build_manifest(
        cfg_npm_only,
        version="0.2.0",
        tagged_at=datetime.now(timezone.utc),
        results=empty_results_for(cfg_npm_only),
    )
    assert m.repo == "<unknown>"


def test_json_serialization():
    m = build_manifest(
        CFG,
        version="0.2.0",
        tagged_at=datetime(2026, 4, 27, 12, 0, 0, tzinfo=timezone.utc),
        results=empty_results_for(CFG),
    )
    parsed = json.loads(json.dumps(m.to_dict()))
    assert parsed["schema"] == "agent-publish/release-manifest/v1"


def test_canonical_bytes_are_deterministic():
    m = build_manifest(
        CFG,
        version="0.2.0",
        tagged_at=datetime(2026, 4, 27, 12, 0, 0, tzinfo=timezone.utc),
        results=empty_results_for(CFG),
    )
    a = canonical_manifest_bytes(m)
    b = canonical_manifest_bytes(m)
    assert a == b
    # JCS sorts keys; ensure repeated invocation yields identical bytes.
    assert b'"schema":"agent-publish/release-manifest/v1"' in a
