# Architecture — agent-publish (Python)

## Goal

Port [`@p-vbordei/agent-publish`](https://github.com/p-vbordei/agent-publish) — a one-shot, multi-registry release publisher — to idiomatic Python while preserving byte-for-byte compatibility with the TypeScript reference's JCS-canonical release manifest. The Python port must pass the same C1–C5 conformance clauses and S1–S5 security tests.

## Module map

Each Python module mirrors one TS source file. Public surface lives under `src/agent_publish/`.

| Python module | TS counterpart | Responsibility |
|---|---|---|
| `config.py` | `src/config.ts` | Strict `publish.yaml` parser; rejects unknown keys, missing required fields, invalid enums. |
| `version.py` | `src/version.ts` | Reads `package.json#version` with semver shape validation. |
| `changelog.py` | `src/changelog.ts` | Extracts the `## [vX.Y.Z]` section from `CHANGELOG.md`. |
| `precheck.py` | `src/precheck.ts` | Clean working tree, tag exists, HEAD SHA matches tag. |
| `manifest.py` | `src/manifest.ts` | Builds `ReleaseManifest`; canonicalizes to RFC 8785 bytes. |
| `registries/npm.py` | `src/registries/npm.ts` | `npm publish` adapter with provenance + trusted-publisher / token fallback. |
| `registries/github_release.py` | `src/registries/github-release.ts` | `gh release create` adapter. |
| `cli.py` | `src/index.ts` | `agent-publish manifest \| publish [--dry-run] [--from-tag X]` dispatcher. |

## Dependency choices

| Concern | Pick | Why |
|---|---|---|
| YAML parser | `PyYAML` (`yaml.safe_load`) | Ubiquitous, safe loader, no exotic tags. |
| JCS canonicalization | `jcs` | Pure-Python RFC 8785 implementation; same byte output as the TS port's `canonicalize` helper. |
| JSON | stdlib `json` | Manifest pretty-print uses `json.dumps(..., indent=2)`; canonical bytes go through `jcs`. |
| HTTP / GitHub API | none (shell out to `gh`) | Mirrors TS reference, which delegates to the `gh` CLI for auth and release creation. |
| Process spawn | stdlib `subprocess` | Used only inside the real `SpawnFn` in `cli.py`; library code never spawns directly. |
| Datetime | stdlib `datetime` | `iso_ms` mirrors JavaScript `Date.toISOString()` (millisecond precision, trailing `Z`). |

No async runtime. No HTTP client. Zero non-stdlib transitive deps beyond PyYAML + jcs.

## SpawnFn pattern

The TS reference threads a `SpawnFn` (typed as `(cmd, args, env) => Promise<{stdout, stderr, code}>`) into every registry adapter. The Python port mirrors this with a plain callable:

```python
SpawnFn = Callable[[str, list[str], Mapping[str, str | None]], SpawnResult]
```

The real implementation in `cli.py` (`_real_spawn`) wraps `subprocess.run`. Tests inject a stub that asserts on the command + args and returns a fabricated `SpawnResult`. Adapters (`npm_publish`, `github_release`) never call `subprocess` directly — they call `opts.spawn(...)`. This keeps the CLI surface offline-testable and lets us assert that `--dry-run` issues only the expected commands.

## Byte-determinism invariants

The release manifest is the only artifact that crosses ports, so it must be reproducible to the byte:

1. **JCS canonicalization** — keys lexicographically sorted, no whitespace, no insignificant zeros.
2. **`tagged_at`** uses millisecond-precision ISO 8601 with a `Z` suffix, matching JS `Date.toISOString()`.
3. **Optional fields are omitted, not nulled** — `to_dict()` skips `None` values to match TS `undefined` drop behavior.
4. **Schema constant** is `agent-publish/release-manifest/v1` (frozen for v0.1).

Conformance C1 hashes the manifest bytes from each port and compares against a recorded fixture.

## Testing strategy

- `tests/test_config.py` — strict-schema acceptance + rejection (C5).
- `tests/test_version.py` — semver shape + missing/malformed `package.json`.
- `tests/test_changelog.py` — section extraction, missing version, malformed headings.
- `tests/test_precheck.py` — dirty tree, missing tag, HEAD/tag mismatch, `--from-tag` override.
- `tests/test_manifest.py` — JCS byte stability, optional-field omission (C1, C4).
- `tests/registries/` — `npm` + `github-release` adapters using `SpawnFn` stubs.
- `tests/test_cli.py` — dispatcher, exit codes, `--dry-run` behavior (C2, C3).
- `tests/conformance/` — C1–C5 wired up as a single `pytest` suite.
- `tests/security/` — S1 token redaction, S2 command injection rejection, S3 `.npmrc` chmod 0600, S4 env scrub, S5 dirty-tree refusal.

Run everything with `uv run pytest -v` (57 tests).
