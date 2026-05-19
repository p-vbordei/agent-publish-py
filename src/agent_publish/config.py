"""publish.yaml loader + strict validator (mirrors src/config.ts)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Union

import yaml


class PublishConfigError(Exception):
    """Raised when publish.yaml fails to load or validate."""


NPM_PACKAGE_RE = re.compile(r"^(@[^/]+/)?[a-z0-9][a-z0-9._-]*$")
PACKAGE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REPO_RE = re.compile(r"^[^/]+/[^/]+$")


@dataclass(frozen=True)
class NpmRegistry:
    kind: str  # "npm"
    package: str | None
    provenance: bool
    trusted_publisher: bool


@dataclass(frozen=True)
class GithubReleaseRegistry:
    kind: str  # "github-release"
    repo: str
    draft: bool
    prerelease: bool


RegistrySpec = Union[NpmRegistry, GithubReleaseRegistry]


@dataclass(frozen=True)
class PackageSpec:
    name: str
    language: str  # only "typescript-bun" for v0.1


@dataclass(frozen=True)
class PublishConfig:
    version: int  # only 1 for v0.1
    package: PackageSpec
    registries: list[RegistrySpec]


_NPM_KEYS = {"kind", "package", "provenance", "trusted_publisher"}
_GH_KEYS = {"kind", "repo", "draft", "prerelease"}
_PACKAGE_KEYS = {"name", "language"}
_ROOT_KEYS = {"version", "package", "registries"}


def _parse_npm(raw: dict[str, Any], idx: int) -> NpmRegistry:
    extra = set(raw.keys()) - _NPM_KEYS
    if extra:
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}: unknown keys {sorted(extra)}"
        )
    pkg = raw.get("package")
    if pkg is not None:
        if not isinstance(pkg, str) or not NPM_PACKAGE_RE.match(pkg):
            raise PublishConfigError(
                f"invalid publish.yaml: registries.{idx}.package: invalid npm package name"
            )
    provenance = raw.get("provenance", True)
    trusted = raw.get("trusted_publisher", True)
    if not isinstance(provenance, bool):
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}.provenance: must be bool"
        )
    if not isinstance(trusted, bool):
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}.trusted_publisher: must be bool"
        )
    return NpmRegistry(
        kind="npm",
        package=pkg,
        provenance=provenance,
        trusted_publisher=trusted,
    )


def _parse_github_release(raw: dict[str, Any], idx: int) -> GithubReleaseRegistry:
    extra = set(raw.keys()) - _GH_KEYS
    if extra:
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}: unknown keys {sorted(extra)}"
        )
    repo = raw.get("repo")
    if not isinstance(repo, str) or not REPO_RE.match(repo):
        raise PublishConfigError(
            f'invalid publish.yaml: registries.{idx}.repo: must be "owner/name"'
        )
    draft = raw.get("draft", False)
    prerelease = raw.get("prerelease", False)
    if not isinstance(draft, bool):
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}.draft: must be bool"
        )
    if not isinstance(prerelease, bool):
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}.prerelease: must be bool"
        )
    return GithubReleaseRegistry(
        kind="github-release",
        repo=repo,
        draft=draft,
        prerelease=prerelease,
    )


def _parse_registry(raw: Any, idx: int) -> RegistrySpec:
    if not isinstance(raw, dict):
        raise PublishConfigError(
            f"invalid publish.yaml: registries.{idx}: must be a mapping"
        )
    kind = raw.get("kind")
    if kind == "npm":
        return _parse_npm(raw, idx)
    if kind == "github-release":
        return _parse_github_release(raw, idx)
    raise PublishConfigError(
        f"invalid publish.yaml: registries.{idx}.kind: unknown registry kind {kind!r}"
    )


def _parse_package(raw: Any) -> PackageSpec:
    if not isinstance(raw, dict):
        raise PublishConfigError("invalid publish.yaml: package: must be a mapping")
    extra = set(raw.keys()) - _PACKAGE_KEYS
    if extra:
        raise PublishConfigError(
            f"invalid publish.yaml: package: unknown keys {sorted(extra)}"
        )
    name = raw.get("name")
    if not isinstance(name, str) or not PACKAGE_NAME_RE.match(name):
        raise PublishConfigError("invalid publish.yaml: package.name: invalid name")
    language = raw.get("language")
    if language != "typescript-bun":
        raise PublishConfigError(
            "invalid publish.yaml: package.language: must be 'typescript-bun'"
        )
    return PackageSpec(name=name, language=language)


def _parse_config(raw: Any) -> PublishConfig:
    if not isinstance(raw, dict):
        raise PublishConfigError("invalid publish.yaml: root must be a mapping")
    extra = set(raw.keys()) - _ROOT_KEYS
    if extra:
        raise PublishConfigError(
            f"invalid publish.yaml: unknown top-level keys {sorted(extra)}"
        )
    if "version" not in raw:
        raise PublishConfigError("invalid publish.yaml: version: required")
    if raw["version"] != 1:
        raise PublishConfigError("invalid publish.yaml: version: must be 1")
    if "package" not in raw:
        raise PublishConfigError("invalid publish.yaml: package: required")
    if "registries" not in raw:
        raise PublishConfigError("invalid publish.yaml: registries: required")
    pkg = _parse_package(raw["package"])
    regs_raw = raw["registries"]
    if not isinstance(regs_raw, list) or len(regs_raw) == 0:
        raise PublishConfigError(
            "invalid publish.yaml: registries: must contain at least one entry"
        )
    regs = [_parse_registry(r, i) for i, r in enumerate(regs_raw)]
    return PublishConfig(version=1, package=pkg, registries=regs)


def load_publish_config(path: str) -> PublishConfig:
    """Load and validate a publish.yaml file from disk."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
    except FileNotFoundError:
        raise
    except (yaml.YAMLError, OSError) as err:
        raise PublishConfigError(f"failed to read or parse {path}: {err}") from err
    return _parse_config(raw)
