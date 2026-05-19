# Contributing

Thanks for your interest in `agent-publish-py`. Issues and PRs are welcome.

## Ground rules

- The TypeScript reference at [`@p-vbordei/agent-publish`](https://github.com/p-vbordei/agent-publish) is the source of truth for behavior. The Python port must preserve byte-identical canonical manifest output and the C1–C5 conformance contract.
- Public surface changes require an updated `CHANGELOG.md` entry under `Unreleased`.
- All new logic ships with tests. Untested code will not be merged.

## Setup

```bash
git clone https://github.com/p-vbordei/agent-publish-py
cd agent-publish-py
uv sync --extra dev
```

## Test, lint, run

```bash
uv run pytest -v                       # 57 tests
uv run ruff check src tests examples
uv run python examples/quickstart.py   # smoke test
```

## Workflow

1. Open an issue describing the change (or pick an existing one).
2. Branch from `main`. Keep the diff minimal — match existing style.
3. Add or extend tests. Conformance tests live in `tests/conformance/`; security tests in `tests/security/`.
4. Run the full test suite and the quickstart example locally.
5. Update `CHANGELOG.md` under `Unreleased` with a short `### Added` / `### Changed` / `### Fixed` entry.
6. Open a PR. CI must be green before merge.

## Reporting security issues

Email `bordeivlad@gmail.com` — please don't open public issues for security
problems.

## License

By contributing you agree your contribution is licensed under Apache-2.0.
