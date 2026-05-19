"""C2 — dry-run never makes a real publish call."""

from __future__ import annotations

from agent_publish.registries.github_release import GithubReleaseOpts, github_release
from agent_publish.registries.npm import NpmPublishOpts, SpawnResult, npm_publish


def test_c2_npm_dry_run_only_one_call_no_view():
    invoked: list[list[str]] = []

    def spawn(_cmd, args, _env):
        invoked.append(list(args))
        return SpawnResult(stdout="ok", stderr="", code=0)

    npm_publish(
        NpmPublishOpts(
            cwd="/tmp/x",
            package_name="x",
            version="1.0.0",
            provenance=True,
            trusted_publisher=True,
            dry_run=True,
            spawn=spawn,
            env={},
        )
    )
    assert len(invoked) == 1  # no follow-up `npm view` for dry-run
    assert "--dry-run" in invoked[0]


def test_c2_github_release_dry_run_never_invokes_gh():
    state = {"called": False}

    def spawn(_cmd, _args, _env):
        state["called"] = True
        return SpawnResult(stdout="", stderr="", code=0)

    github_release(
        GithubReleaseOpts(
            repo="o/r",
            version="1.0.0",
            notes="x",
            draft=False,
            prerelease=False,
            dry_run=True,
            spawn=spawn,
            env={},
            cwd="/tmp/x",
        )
    )
    assert state["called"] is False
