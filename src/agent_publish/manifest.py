"""Build the release manifest object (mirrors src/manifest.ts)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import jcs

from .config import GithubReleaseRegistry, NpmRegistry, PublishConfig

SCHEMA = "agent-publish/release-manifest/v1"


@dataclass
class RegistryResult:
    name: str  # "npm" | "github-release"
    url: str | None = None
    package: str | None = None
    version: str | None = None
    sha256: str | None = None
    provenance: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"name": self.name}
        if self.url is not None:
            out["url"] = self.url
        if self.package is not None:
            out["package"] = self.package
        if self.version is not None:
            out["version"] = self.version
        if self.sha256 is not None:
            out["sha256"] = self.sha256
        if self.provenance is not None:
            out["provenance"] = self.provenance
        return out


@dataclass
class ReleaseManifest:
    schema: str
    version: str
    repo: str
    tagged_at: str  # ISO 8601 UTC
    registries: list[RegistryResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "version": self.version,
            "repo": self.repo,
            "tagged_at": self.tagged_at,
            "registries": [r.to_dict() for r in self.registries],
        }


def _iso(dt: datetime) -> str:
    """Mirror Date.toISOString(): millisecond precision, trailing Z."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S") + f".{dt.microsecond // 1000:03d}Z"


def _infer_repo(cfg: PublishConfig) -> str:
    for r in cfg.registries:
        if isinstance(r, GithubReleaseRegistry):
            return r.repo
    return "<unknown>"


def build_manifest(
    cfg: PublishConfig,
    version: str,
    tagged_at: datetime,
    results: list[RegistryResult],
) -> ReleaseManifest:
    return ReleaseManifest(
        schema=SCHEMA,
        version=version,
        repo=_infer_repo(cfg),
        tagged_at=_iso(tagged_at),
        registries=results,
    )


def empty_results_for(cfg: PublishConfig) -> list[RegistryResult]:
    out: list[RegistryResult] = []
    for r in cfg.registries:
        if isinstance(r, NpmRegistry):
            entry = RegistryResult(name="npm", provenance=r.provenance)
            if r.package is not None:
                entry.package = r.package
            out.append(entry)
        else:
            out.append(RegistryResult(name="github-release"))
    return out


def canonical_manifest_bytes(manifest: ReleaseManifest) -> bytes:
    """RFC 8785 JCS canonicalization of the manifest, byte-deterministic."""
    return jcs.canonicalize(manifest.to_dict())
