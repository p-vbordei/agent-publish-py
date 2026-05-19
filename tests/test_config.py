"""Mirrors tests/config.test.ts."""

from __future__ import annotations

import os
import tempfile

import pytest

from agent_publish.config import (
    GithubReleaseRegistry,
    NpmRegistry,
    PublishConfigError,
    load_publish_config,
)

VALID = """version: 1
package:
  name: agent-id
  language: typescript-bun
registries:
  - kind: npm
    package: agent-id
    provenance: true
    trusted_publisher: true
  - kind: github-release
    repo: p-vbordei/agent-id
    draft: false
    prerelease: false
"""


def _write_tmp(yaml_text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="ap-cfg-", suffix=".yaml")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(yaml_text)
    return path


def test_parses_valid_2_registry_config():
    p = _write_tmp(VALID)
    cfg = load_publish_config(p)
    assert cfg.version == 1
    assert cfg.package.name == "agent-id"
    assert len(cfg.registries) == 2
    assert isinstance(cfg.registries[0], NpmRegistry)
    assert isinstance(cfg.registries[1], GithubReleaseRegistry)


def test_npm_defaults_provenance_and_trusted_publisher_true():
    yaml_text = """version: 1
package:
  name: x
  language: typescript-bun
registries:
  - kind: npm
"""
    cfg = load_publish_config(_write_tmp(yaml_text))
    npm = cfg.registries[0]
    assert isinstance(npm, NpmRegistry)
    assert npm.provenance is True
    assert npm.trusted_publisher is True


def test_rejects_empty_registries():
    yaml_text = """version: 1
package:
  name: x
  language: typescript-bun
registries: []
"""
    with pytest.raises(PublishConfigError):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_invalid_version():
    yaml_text = """version: 2
package:
  name: x
  language: typescript-bun
registries:
  - kind: npm
"""
    with pytest.raises(PublishConfigError, match="version"):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_unknown_registry_kind():
    yaml_text = """version: 1
package:
  name: x
  language: typescript-bun
registries:
  - kind: alien
"""
    with pytest.raises(PublishConfigError):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_extra_top_level_key():
    yaml_text = VALID + "extra: nope\n"
    with pytest.raises(PublishConfigError):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_extra_package_key():
    yaml_text = """version: 1
package:
  name: x
  language: typescript-bun
  weird: y
registries:
  - kind: npm
"""
    with pytest.raises(PublishConfigError):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_unknown_language():
    yaml_text = """version: 1
package:
  name: x
  language: rust-cargo
registries:
  - kind: npm
"""
    with pytest.raises(PublishConfigError, match="language"):
        load_publish_config(_write_tmp(yaml_text))


def test_rejects_malformed_github_release_repo():
    yaml_text = """version: 1
package:
  name: x
  language: typescript-bun
registries:
  - kind: github-release
    repo: norepo
"""
    with pytest.raises(PublishConfigError, match="repo"):
        load_publish_config(_write_tmp(yaml_text))
