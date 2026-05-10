# AGENTS.md

This file is the canonical context document for AI coding agents (Claude Code,
Codex, Cursor, Gemini CLI, and friends) working in this repository. It follows
the [agents.md](https://agents.md) convention. Humans should read
[`README.md`](README.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md) first; this
file complements those by giving an agent everything it needs to make a
correct, CI-clean change without re-discovering the repo.

If you update repository structure, tooling, or contribution rules, please
keep this file in sync.

## What AP2 is

The **Agent Payments Protocol (AP2)** defines mandates, receipts, and message
flows that let AI agents transact on behalf of users with cryptographic,
auditable authorization. The core specification has been donated to the
[FIDO Alliance](https://blog.google/products-and-platforms/platforms/google-pay/agent-payments-protocol-fido-alliance/);
this repository hosts the **SDK** and **reference samples**.

> Contributions to this repo going forward are to the samples and SDK only.
> Specification changes belong upstream at FIDO. — `CONTRIBUTING.md`

## Repository layout

```text
AP2/
├── code/
│   ├── sdk/python/ap2/        # The Python SDK (the primary artifact)
│   │   ├── models/            # Pydantic models for mandates, carts, receipts
│   │   ├── schemas/           # Canonical JSON Schemas (source of truth)
│   │   ├── sdk/               # Runtime: mandate wrappers, SD-JWT, chains
│   │   │   └── generated/     # GENERATED from schemas/ — do not hand-edit
│   │   └── tests/             # SDK unit tests
│   ├── samples/
│   │   ├── python/            # Python roles + scenarios (uv workspace)
│   │   │   ├── src/roles/     # merchant, shopping, credentials, processor
│   │   │   ├── src/common/    # Shared A2A + server helpers
│   │   │   └── scenarios/a2a/ # human-present/, human-not-present/ × cards/, x402/
│   │   ├── go/                # Go reference servers + scenarios (Makefile)
│   │   ├── android/           # Android shopping assistant + DPC scenario
│   │   └── certs/             # Test CA / leaf certs for SD-JWT trust
│   └── web-client/            # Vite + React + TypeScript demo UI
├── docs/                      # MkDocs sources: spec, flows, FAQ, glossary
│   └── ap2/                   # specification.md, flows.md, etc.
├── scripts/format.sh          # Local formatter (markdownlint + ruff + shfmt)
├── pyproject.toml             # Root project (the `ap2` package + uv workspace)
├── .ruff.toml                 # Ruff config — Google Python Style Guide
├── .cspell.json               # Spellcheck config (CI-enforced)
└── .github/                   # Workflows, CODEOWNERS, PR template
```

The **SDK** under `code/sdk/python/ap2/` is the package exposed by the root
`pyproject.toml`. Schemas in `schemas/` are the source of truth and the
Pydantic types in `sdk/generated/` are emitted from them — never hand-edit
files under `sdk/generated/`.

## Toolchain

| Stack | Version / tool | Notes |
| --- | --- | --- |
| Python | `>=3.11` (CI uses 3.13 for docs) | Managed with [`uv`](https://docs.astral.sh/uv/) |
| Go | `1.24+` | See `code/samples/go/go.mod` |
| Node | LTS | For `code/web-client/` (Vite + React + TS) |
| Android | Gradle | See `code/samples/android/` |
| Docs | MkDocs | `requirements-docs.txt`, `mkdocs.yml` |
| Lint | Ruff, markdownlint, cspell, super-linter | See `.ruff.toml`, `.github/linters/` |

## Setup

Prerequisites: Python 3.11+, [`uv`](https://docs.astral.sh/uv/getting-started/installation/),
and a Google AI Studio API key **or** Vertex AI credentials.

```sh
# Authentication — choose one (see README for full options):
export GOOGLE_API_KEY='your_key'
# …or, for Vertex AI:
# export GOOGLE_GENAI_USE_VERTEXAI=true
# export GOOGLE_CLOUD_PROJECT='your-project-id'
# export GOOGLE_CLOUD_LOCATION='global'
```

`uv` resolves dependencies from the workspace declared in the root
`pyproject.toml` (members include `code/samples/python`). You generally do not
need to run `uv sync` manually — each scenario's `run.sh` handles installation.

## Common dev tasks

### Run a scenario

Always run from the repository root.

```sh
# Human-present, card payment (A2A):
bash code/samples/python/scenarios/a2a/human-present/cards/run.sh

# Human-not-present, x402 payment:
bash code/samples/python/scenarios/a2a/human-not-present/x402/run.sh
```

Every scenario has a `README.md` describing prerequisites, ports used, and
expected output. Logs go to `.logs/` at the repo root.

### Format and lint locally

```sh
# Auto-format markdown + shell + Python (changed files only):
bash scripts/format.sh

# Format every tracked Python file (use sparingly):
bash scripts/format.sh --all

# Apply Ruff's unsafe fixes:
bash scripts/format.sh --unsafe-fixes
```

`scripts/format.sh` runs `markdownlint --fix`, `shfmt`, `autoflake`,
`ruff check --fix-only`, and `ruff format`. It only touches files changed
relative to `origin/main` unless you pass `--all`.

### Run Python tests

```sh
# SDK unit tests (collection pattern is *_tests.py — see pyproject.toml):
uv run pytest

# A specific test file:
uv run pytest code/sdk/python/ap2/tests/<file>_tests.py
```

### Build / test Go samples

```sh
cd code/samples/go
make fmt lint build test
```

### Build the docs site

```sh
pip install -r requirements-docs.txt
mkdocs serve   # local preview at http://127.0.0.1:8000
mkdocs build   # what CI runs on PRs that touch docs/
```

## CI checks your PR must pass

The following GitHub Actions run on every PR — make sure they pass before
requesting review:

1. **Lint Code Base** (`.github/workflows/linter.yaml`) — super-linter slim
   over changed files. Validates Markdown (markdownlint config at
   `.github/linters/.markdownlint.json`), shell (shellcheck), YAML, JSON,
   etc. `code/samples/`, `.github/`, and `.vscode/` are excluded.
2. **Check Spelling** (`.github/workflows/spellcheck.yaml`) —
   [cspell](https://cspell.org/) on incrementally changed files only. If
   you introduce a new domain term, add it to
   [`.cspell/custom-words.txt`](.cspell/custom-words.txt) (one word per
   line, the file is sorted on each run by `scripts/format.sh`).
3. **Conventional Commits** (`.github/workflows/conventional-commits.yml`)
   — your **PR title** must follow
   [Conventional Commits](https://www.conventionalcommits.org/), e.g.
   `feat(sdk): add X`, `fix(samples): Y`, `docs: Z`.
4. **Docs Build and Deploy** (`.github/workflows/docs.yml`) — only runs
   when `docs/**`, `mkdocs.yml`, `requirements-docs.txt`, or the workflow
   itself change. PRs run `mkdocs build`.

There is no Python test workflow yet; still run `uv run pytest` locally on
SDK changes.

## Conventions

### Python style

- Follow the [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html).
  `.ruff.toml` is configured to enforce it (line length 80, 4-space indent,
  pydocstyle, pep8-naming, isort, etc.).
- Type hints required (`ANN` rules enabled, with a few exceptions — see
  `.ruff.toml`).
- Prefer `pathlib` over `os.path` (PTH rules).
- Logging over `print` is preferred, but `print` is allowed in samples and
  CLI scripts (T201 ignored).
- Generated code under `code/sdk/python/ap2/sdk/generated/` is excluded from
  Ruff via `extend-exclude`. Edit the schemas, not the generated output.

### Go style

`make fmt lint` in `code/samples/go/` runs `go fmt ./...` and `go vet ./...`.

### Markdown

- markdownlint is enforced in CI; see `.github/linters/.markdownlint.json`.
- MD013 (line length) and MD024 (duplicate headings) are disabled; MD007
  uses 4-space list indents.
- `.prettierrc` sets `proseWrap: always`, `printWidth: 80`, 4-space tabs for
  Markdown — match those when editing prose.

### Commits and PRs

- One concern per PR; keep diffs focused.
- PR title MUST be a Conventional Commit. Examples in this repo:
  `feat: Add Vertex AI authentication support`,
  `fix(uvlock): registry`,
  `docs: align acronym MPP`.
- Fill in the [PR template](.github/PULL_REQUEST_TEMPLATE.md) checklist.
- All PRs require review by `@google-agentic-commerce/google-payments-swe`
  (see `.github/CODEOWNERS`).
- Contributors must sign Google's [CLA](https://cla.developers.google.com/)
  before a PR can be merged.

## Where to look first

- **Protocol questions** — start at [`docs/ap2/specification.md`](docs/ap2/specification.md),
  then `docs/ap2/flows.md`, `checkout_mandate.md`, `payment_mandate.md`,
  `agent_authorization.md`, `security_and_privacy_considerations.md`.
- **SDK API reference** — [`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md)
  has a full diagram of the SD-JWT chain primitives and how they slot into
  the flow.
- **End-to-end examples** — each scenario `README.md` under
  `code/samples/{python,go,android}/scenarios/` walks through a full run.
- **Glossary / FAQ** — [`docs/glossary.md`](docs/glossary.md),
  [`docs/faq.md`](docs/faq.md).

## Things not to do

- **Do not edit** generated files under `code/sdk/python/ap2/sdk/generated/`
  — change the JSON Schemas in `code/sdk/python/ap2/schemas/` and re-run the
  generator.
- **Do not propose specification changes** in this repo — the spec is owned
  by FIDO. SDK and sample changes only.
- **Do not commit secrets**. `.env` files are gitignored; keep API keys
  there. Test certificates live under `code/samples/certs/`.
- **Do not bypass `cspell`** — add new domain terms to
  `.cspell/custom-words.txt` instead of disabling rules.
- **Do not skip the CLA**. PRs cannot be merged until it is signed.

## Verifying your change

Before opening a PR, an agent should at minimum:

1. Run `bash scripts/format.sh` (or `--all` if you touched many files).
2. If you changed Python in the SDK, run `uv run pytest`.
3. If you changed `docs/**`, run `mkdocs build` and skim the rendered output.
4. If you changed a scenario, run its `run.sh` end-to-end at least once.
5. Confirm your PR title is a valid Conventional Commit.
6. Confirm new terms are in `.cspell/custom-words.txt`.
