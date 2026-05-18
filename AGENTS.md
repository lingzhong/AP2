# AGENTS.md

Context for AI coding agents (and humans) contributing to the Agent Payments
Protocol (AP2) repository. Keep changes scoped and consult
[`CONTRIBUTING.md`](CONTRIBUTING.md) for the full process and CLA
requirement.

## What this repository is

AP2 is an open protocol for agent-led payments. The core specification has
been donated to the FIDO Alliance, so contributions here are limited to the
SDK, samples, and documentation — see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Where things live

- [`docs/`](docs/) — specification, flows, FAQ, and MkDocs sources
  (rendered via [`mkdocs.yml`](mkdocs.yml)).
- [`code/sdk/`](code/sdk/) — the SDK:
    - [`code/sdk/python/ap2/`](code/sdk/python/ap2/) — the Python SDK, the
      primary artifact. Layout details in
      [`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md).
    - [`code/sdk/schemas/`](code/sdk/schemas/) — canonical JSON Schemas;
      the Pydantic models under `ap2/sdk/generated/` are emitted from
      these.
- [`code/samples/`](code/samples/) — end-to-end reference scenarios in
  `python/`, `go/`, and `android/`.
- [`code/web-client/`](code/web-client/) — Vite + React + TypeScript demo
  client.
- [`scripts/format.sh`](scripts/format.sh) — formats Markdown, shell, and
  changed Python files.

For higher-level orientation, re-read [`README.md`](README.md) and
[`code/README.md`](code/README.md).

## Local development

### Python SDK

Python 3.11 or newer is required.

```bash
pip install -e .
pytest
```

The root [`pyproject.toml`](pyproject.toml) exposes the `ap2` package and
discovers tests matching `*_tests.py` (see `[tool.pytest.ini_options]`).
The samples workspace at
[`code/samples/python/`](code/samples/python/) is wired via
`[tool.uv.workspace]`.

### Go samples

```bash
cd code/samples/go && make
```

### Android sample

Open the project in Android Studio. The `digital-payment-credentials`
scenario reads `GEMINI_API_KEY` from `local.properties` (see the scenario
README).

### Web client

```bash
cd code/web-client
npm install
npm run dev
```

## Conventions

- **Python** follows the Google Python Style Guide — 80 columns, 4-space
  indent, Google-style docstring conventions — enforced by `ruff` per
  [`.ruff.toml`](.ruff.toml). Generated code under
  `code/sdk/python/ap2/sdk/generated/` is excluded.
- **Markdown** is wrapped at 80 columns
  ([`.prettierrc`](.prettierrc) — `proseWrap: always`) and linted with the
  rules in
  [`.github/linters/.markdownlint.json`](.github/linters/.markdownlint.json).
- **Spelling** is checked by `cspell` per [`.cspell.json`](.cspell.json).
  Add project-specific terms to
  [`.cspell/custom-words.txt`](.cspell/custom-words.txt);
  [`scripts/format.sh`](scripts/format.sh) keeps that file sorted.
- **Commits and PR titles** follow
  [Conventional Commits](https://www.conventionalcommits.org/) — for
  example `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`. PR
  titles are validated in CI.

Format the files you have touched:

```bash
scripts/format.sh
```

Or format the full tree:

```bash
scripts/format.sh --all
```

## Tests

The Python test suite is the main one a typical change needs to run:

```bash
pytest
```

It exercises SD-JWT issuance, KB-SD-JWT chain verification, mandate
wrappers, and constraint enforcement. See
[`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md)
for the runtime model and how the primitives fit together.

## CI checks your PR must pass

| Workflow | Purpose |
| --- | --- |
| [`linter.yaml`](.github/workflows/linter.yaml) | super-linter (Markdown, shell, and others) on changed files. |
| [`spellcheck.yaml`](.github/workflows/spellcheck.yaml) | `cspell` on changed files. |
| [`conventional-commits.yml`](.github/workflows/conventional-commits.yml) | Validates the PR title. |
| [`docs.yml`](.github/workflows/docs.yml) | Builds the MkDocs site when documentation changes. |

Files under `code/samples/`, `.github/`, and `.vscode/`, plus
`CODE_OF_CONDUCT.md` and `CHANGELOG.md`, are excluded from super-linter (see
`FILTER_REGEX_EXCLUDE` in
[`linter.yaml`](.github/workflows/linter.yaml)).

## Before opening a PR

1. Sign the [Google CLA](https://cla.developers.google.com/) — see
   [`CONTRIBUTING.md`](CONTRIBUTING.md).
1. Keep the change focused; one issue per PR when practical.
1. Run `scripts/format.sh` and the relevant tests.
1. Reference the issue in the PR description with `Fixes #N`.

## Further reading

- Specification:
  [`docs/ap2/specification.md`](docs/ap2/specification.md).
- Mandates:
  [`docs/ap2/payment_mandate.md`](docs/ap2/payment_mandate.md),
  [`docs/ap2/checkout_mandate.md`](docs/ap2/checkout_mandate.md).
- Implementation considerations:
  [`docs/ap2/implementation_considerations.md`](docs/ap2/implementation_considerations.md).
- SDK internals:
  [`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md).
