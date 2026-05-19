"""C5 — publish.yaml strict schema."""

from __future__ import annotations

import os
import tempfile

import pytest

from agent_publish.config import PublishConfigError, load_publish_config


def _write_tmp(yaml: str) -> str:
    fd, path = tempfile.mkstemp(prefix="c5-", suffix=".yaml")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(yaml)
    return path


def test_c5_rejects_empty_registries():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\nregistries: []\n"
            )
        )


def test_c5_rejects_missing_version_key():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "package:\n  name: x\n  language: typescript-bun\nregistries:\n  - kind: npm\n"
            )
        )


def test_c5_rejects_unknown_top_level_key():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\n"
                "registries:\n  - kind: npm\nextra: y\n"
            )
        )


def test_c5_rejects_unknown_registry_kind():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\n"
                "registries:\n  - kind: alien\n"
            )
        )


def test_c5_rejects_unknown_package_field():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\n  weird: y\n"
                "registries:\n  - kind: npm\n"
            )
        )


def test_c5_rejects_unknown_registry_field_npm():
    with pytest.raises(PublishConfigError):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\n"
                "registries:\n  - kind: npm\n    weird: y\n"
            )
        )


def test_c5_rejects_malformed_github_release_repo():
    with pytest.raises(PublishConfigError, match="repo"):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: typescript-bun\n"
                "registries:\n  - kind: github-release\n    repo: norepo\n"
            )
        )


def test_c5_rejects_unknown_language():
    with pytest.raises(PublishConfigError, match="language"):
        load_publish_config(
            _write_tmp(
                "version: 1\npackage:\n  name: x\n  language: rust-cargo\n"
                "registries:\n  - kind: npm\n"
            )
        )
