"""C4 — emitted manifest validates against agent-publish/release-manifest/v1."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from agent_publish.config import (
    GithubReleaseRegistry,
    NpmRegistry,
    PackageSpec,
    PublishConfig,
)
from agent_publish.manifest import build_manifest, empty_results_for, RegistryResult

ALLOWED_TOP = {"schema", "version", "repo", "tagged_at", "registries"}
ALLOWED_REG = {"name", "url", "package", "version", "sha256", "provenance"}
ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$"
)


def _validate(m_dict: dict) -> None:
    assert set(m_dict.keys()) == ALLOWED_TOP
    assert m_dict["schema"] == "agent-publish/release-manifest/v1"
    assert isinstance(m_dict["version"], str)
    assert isinstance(m_dict["repo"], str)
    assert ISO_RE.match(m_dict["tagged_at"]), m_dict["tagged_at"]
    assert isinstance(m_dict["registries"], list)
    for reg in m_dict["registries"]:
        extra = set(reg.keys()) - ALLOWED_REG
        assert not extra, f"extra registry keys: {extra}"
        assert reg["name"] in {"npm", "github-release"}


def test_c4_manifest_validates():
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
    m = build_manifest(
        cfg,
        version="0.2.0",
        tagged_at=datetime(2026, 4, 27, 12, 0, 0, tzinfo=timezone.utc),
        results=[
            RegistryResult(
                name="npm",
                package="agent-id",
                version="0.2.0",
                url="https://www.npmjs.com/package/agent-id/v/0.2.0",
                sha256="sha512-abc==",
                provenance=True,
            ),
            RegistryResult(
                name="github-release",
                url="https://github.com/p-vbordei/agent-id/releases/tag/v0.2.0",
            ),
        ],
    )
    _validate(m.to_dict())


def test_c4_empty_results_validate():
    cfg = PublishConfig(
        version=1,
        package=PackageSpec(name="x", language="typescript-bun"),
        registries=[NpmRegistry(kind="npm", package=None, provenance=True, trusted_publisher=True)],
    )
    m = build_manifest(
        cfg,
        version="1.0.0",
        tagged_at=datetime.now(timezone.utc),
        results=empty_results_for(cfg),
    )
    _validate(m.to_dict())
