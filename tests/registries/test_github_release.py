"""Mirrors tests/registries/github-release.test.ts."""

from __future__ import annotations

import pytest

from agent_publish.registries.github_release import GithubReleaseOpts, github_release
from agent_publish.registries.npm import RegistryError, SpawnResult


def test_dry_run_skips_gh_returns_predicted_url():
    state = {"called": False}

    def spawn(_cmd, _args, _env):
        state["called"] = True
        return SpawnResult(stdout="", stderr="", code=0)

    r = github_release(
        GithubReleaseOpts(
            repo="p-vbordei/agent-id",
            version="0.2.0",
            notes="### Added\n- thing\n",
            draft=False,
            prerelease=False,
            dry_run=True,
            spawn=spawn,
            env={},
            cwd="/tmp/x",
        )
    )
    assert state["called"] is False
    assert r.url == "https://github.com/p-vbordei/agent-id/releases/tag/v0.2.0"


def test_real_release_invokes_gh_with_notes_file():
    captured = {}

    def spawn(cmd, args, _env):
        captured["cmd"] = cmd
        captured["args"] = args
        return SpawnResult(
            stdout="https://github.com/p-vbordei/agent-id/releases/tag/v0.2.0\n",
            stderr="",
            code=0,
        )

    r = github_release(
        GithubReleaseOpts(
            repo="p-vbordei/agent-id",
            version="0.2.0",
            notes="### Added\n- thing\n",
            draft=False,
            prerelease=False,
            dry_run=False,
            spawn=spawn,
            env={},
            cwd="/tmp/x",
        )
    )
    assert captured["cmd"] == "gh"
    assert "release" in captured["args"]
    assert "create" in captured["args"]
    assert "v0.2.0" in captured["args"]
    assert "--notes-file" in captured["args"]
    assert r.url == "https://github.com/p-vbordei/agent-id/releases/tag/v0.2.0"


def test_passes_draft_and_prerelease_flags():
    captured = {}

    def spawn(_cmd, args, _env):
        captured["args"] = args
        return SpawnResult(stdout="https://github.com/o/r/releases/tag/v1", stderr="", code=0)

    github_release(
        GithubReleaseOpts(
            repo="o/r",
            version="1.0.0",
            notes="x",
            draft=True,
            prerelease=True,
            dry_run=False,
            spawn=spawn,
            env={},
            cwd="/tmp/x",
        )
    )
    assert "--draft" in captured["args"]
    assert "--prerelease" in captured["args"]


def test_failure_raises_registry_error():
    def spawn(_cmd, _args, _env):
        return SpawnResult(stdout="", stderr="release exists", code=1)

    with pytest.raises(RegistryError):
        github_release(
            GithubReleaseOpts(
                repo="o/r",
                version="1.0.0",
                notes="x",
                draft=False,
                prerelease=False,
                dry_run=False,
                spawn=spawn,
                env={},
                cwd="/tmp/x",
            )
        )
