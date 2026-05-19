"""Mirrors tests/registries/npm.test.ts."""

from __future__ import annotations

import pytest

from agent_publish.registries.npm import (
    NpmPublishOpts,
    RegistryError,
    SpawnResult,
    npm_publish,
)


def _make_spawn(scripted):
    state = {"i": 0}

    def spawn(_cmd, _args, _env):
        i = state["i"]
        r = scripted[i] if i < len(scripted) else {}
        state["i"] = i + 1
        return SpawnResult(
            stdout=r.get("stdout", ""),
            stderr=r.get("stderr", ""),
            code=r.get("code", 0),
        )

    return spawn


def test_dry_run_invokes_npm_publish_dry_run_and_no_url():
    captured = {}

    def spawn(cmd, args, _env):
        captured["cmd"] = cmd
        captured["args"] = args
        return SpawnResult(stdout="+ agent-id@0.2.0", stderr="", code=0)

    r = npm_publish(
        NpmPublishOpts(
            cwd="/tmp/x",
            package_name="agent-id",
            version="0.2.0",
            provenance=True,
            trusted_publisher=True,
            dry_run=True,
            spawn=spawn,
            env={},
        )
    )
    assert captured["cmd"] == "npm"
    assert "--dry-run" in captured["args"]
    assert "--provenance" in captured["args"]
    assert r.url is None
    assert r.package == "agent-id"


def test_real_publish_queries_integrity_and_returns_full_result():
    spawn = _make_spawn(
        [
            {"stdout": "+ agent-id@0.2.0", "code": 0},
            {"stdout": '"sha512-abc123=="', "code": 0},
        ]
    )
    r = npm_publish(
        NpmPublishOpts(
            cwd="/tmp/x",
            package_name="agent-id",
            version="0.2.0",
            provenance=True,
            trusted_publisher=True,
            dry_run=False,
            spawn=spawn,
            env={},
        )
    )
    assert r.name == "npm"
    assert r.url == "https://www.npmjs.com/package/agent-id/v/0.2.0"
    assert r.sha256 == "sha512-abc123=="
    assert r.provenance is True


def test_publish_failure_raises_registry_error():
    spawn = _make_spawn([{"stderr": "EPUBLISHCONFLICT", "code": 1}])
    with pytest.raises(RegistryError):
        npm_publish(
            NpmPublishOpts(
                cwd="/tmp/x",
                package_name="agent-id",
                version="0.2.0",
                provenance=True,
                trusted_publisher=True,
                dry_run=False,
                spawn=spawn,
                env={},
            )
        )


def test_trusted_publisher_false_requires_npm_token():
    spawn = _make_spawn([{"code": 0}])
    with pytest.raises(RegistryError, match="NPM_TOKEN"):
        npm_publish(
            NpmPublishOpts(
                cwd="/tmp/x",
                package_name="agent-id",
                version="0.2.0",
                provenance=True,
                trusted_publisher=False,
                dry_run=False,
                spawn=spawn,
                env={},
            )
        )


def test_trusted_publisher_false_with_token_writes_userconfig():
    captured = {}

    def spawn(_cmd, args, _env):
        captured["args"] = args
        return SpawnResult(stdout="+ x@1.0.0", stderr="", code=0)

    npm_publish(
        NpmPublishOpts(
            cwd="/tmp/x",
            package_name="x",
            version="1.0.0",
            provenance=True,
            trusted_publisher=False,
            dry_run=True,
            spawn=spawn,
            env={"NPM_TOKEN": "npm_FAKE"},
        )
    )
    assert "--userconfig" in captured["args"]
