# AGENTS.md

This file is the canonical entry point for AI coding assistants
(such as Claude Code, Cursor, Gemini Code Assist, Aider, GitHub
Copilot Workspace, and OpenAI Codex) working in this repository.
It follows the cross-tool [`AGENTS.md`](https://agents.md/) convention.
Humans should still start with [`README.md`](README.md) and
[`CONTRIBUTING.md`](CONTRIBUTING.md); this file is a concise,
machine-friendly companion that focuses on **how to navigate, build,
test, and submit changes** to AP2.

## What this repository is

The Agent Payments Protocol (AP2) is an open protocol that lets AI
agents transact on behalf of users using cryptographically signed
**mandates**. This repository hosts:

- The protocol **documentation and specification sources** under
    [`docs/`](docs/).
- The **Python SDK** (`ap2`) — Pydantic models, JSON schemas, and the
    SD-JWT / KB-SD-JWT runtime that issues, presents, and verifies
    mandates and receipts.
- **Reference sample agents** in Python, Go, and Android demonstrating
    end-to-end flows (cards, x402, human-present, human-not-present).
- A Vite + React **demo web client**.

> **Scope guardrail:** the normative protocol specification has been
> donated to the FIDO Alliance. Contributions to *this* repo are
> limited to the **samples and SDK**. Do not propose specification
> changes here — see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Repository layout

```text
.
├── docs/                              # MkDocs sources, spec, FAQ, glossary
├── code/
│   ├── sdk/
│   │   ├── python/ap2/
│   │   │   ├── models/                # Pydantic mandate / receipt models
│   │   │   ├── sdk/                   # SD-JWT runtime (see sdk/README.md)
│   │   │   │   ├── sdjwt/             # RFC 9901 SD-JWT + KB-SD-JWT primitives
│   │   │   │   ├── generated/         # Models generated from JSON schemas
│   │   │   │   ├── mandate.py         # MandateClient facade
│   │   │   │   └── receipt_wrapper.py # ReceiptClient
│   │   │   └── tests/                 # pytest suite (files end in _tests.py)
│   │   └── schemas/                   # Canonical JSON Schemas (ap2/, ucp/)
│   ├── samples/
│   │   ├── python/
│   │   │   ├── src/                   # Sample agents and servers
│   │   │   └── scenarios/             # Runnable end-to-end demos
│   │   ├── go/                        # Go agents + Makefile
│   │   └── android/                   # Android shopping assistant
│   └── web-client/                    # Vite + React demo UI
├── scripts/
│   └── format.sh                      # Repo-wide formatter (md/sh/py)
├── .github/
│   ├── workflows/                     # CI (lint, spellcheck, docs, release)
│   └── linters/.markdownlint.json     # Markdown lint config
├── .cspell.json                       # cspell configuration
└── .cspell/custom-words.txt           # Project-specific allowed words
```

The SDK README at
[`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md)
is the most detailed reference for the SD-JWT runtime — read it before
touching anything under `sdk/sdjwt/`.

## Toolchain

- **Python:** `>= 3.11` (CI runs on 3.13 for docs).
- **Package manager:** [`uv`](https://docs.astral.sh/uv/) — the
    repository uses a `uv` workspace (`pyproject.toml` at the root,
    member at `code/samples/python/`). Prefer `uv pip` / `uv run` over
    plain `pip`.
- **Go:** standard `go` toolchain plus `make` for
    [`code/samples/go/`](code/samples/go/).
- **Node:** v18+ for the web client (`code/web-client/`, Vite +
    React + TypeScript).
- **LLM provider for samples:** Agent Development Kit (ADK) with
    Gemini. Configure either `GOOGLE_API_KEY` or Vertex AI via
    `GOOGLE_GENAI_USE_VERTEXAI=true` plus `GOOGLE_CLOUD_PROJECT`. See
    [`README.md`](README.md) for full setup.

## Common commands

### Install the SDK locally

```sh
uv pip install -e .
```

### Run a sample scenario

Each scenario has its own `run.sh`. From the repo root:

```sh
bash code/samples/python/scenarios/a2a/human-present/cards/run.sh
```

Other scenarios live under
`code/samples/{python,go,android}/scenarios/`; consult the scenario's
own `README.md` for prerequisites.

### Tests

The Python SDK uses `pytest` with a custom file pattern (files end in
`_tests.py`, not `test_*.py` — configured in the root
`pyproject.toml`).

```sh
uv run pytest code/sdk/python/ap2/tests
```

Go samples:

```sh
make -C code/samples/go test
```

### Format and lint

The repo ships an opinionated formatter that mirrors what CI expects:

```sh
bash scripts/format.sh            # formats files changed vs origin/main
bash scripts/format.sh --all      # formats every tracked file
```

It runs, in order:

1. Sorts `.cspell/custom-words.txt`.
1. `markdownlint --fix` over `docs/` using
    `.github/linters/.markdownlint.json`.
1. `shfmt -w` over tracked `*.sh` files.
1. `autoflake`, `ruff check --fix-only`, and `ruff format` over
    changed Python files.

Run these tools globally yourself if you do not want to use the
script:

```sh
markdownlint '**/*.md' --config .github/linters/.markdownlint.json
cspell '**/*.md'
shfmt -d $(git ls-files '*.sh')
ruff check . && ruff format --check .
```

### Web client

```sh
cd code/web-client
npm install
npm run dev          # local dev server
npm run build        # production build
npm run lint         # ESLint
```

### Docs

The site is built with MkDocs Material:

```sh
pip install -r requirements-docs.txt
mkdocs serve         # http://127.0.0.1:8000
mkdocs build         # the PR-check command run in CI
```

## Conventions

### Commits and PR titles

- PR titles **must** follow
    [Conventional Commits](https://www.conventionalcommits.org/). CI
    rejects non-compliant titles via the *Conventional Commits*
    workflow. Common prefixes used here: `feat`, `fix`, `docs`,
    `refactor`, `test`, `chore`, `ci`.
- Releases are automated through
    [`release-please`](https://github.com/googleapis/release-please);
    do **not** edit [`CHANGELOG.md`](CHANGELOG.md) by hand — the bot
    owns it.
- Sign the
    [Google CLA](https://cla.developers.google.com/) before opening a
    PR. The CLA bot will tell you if you have not.

### Python style

- Formatting and import sorting use
    [Ruff](https://docs.astral.sh/ruff/) (run via `scripts/format.sh`);
    no Black, isort, or flake8 separately.
- `autoflake` is used to strip unused imports.
- Tests live in `*_tests.py` files next to the package they exercise.

### Shell style

- `shfmt` is the source of truth. The
    [`.editorconfig`](.editorconfig) pins shell to **2-space**
    indentation. Every `run.sh` begins with `set -e`.

### Markdown and spelling

- Lint config:
    [`.github/linters/.markdownlint.json`](.github/linters/.markdownlint.json).
    Notable: `MD013` (line length) and `MD024` (duplicate headings)
    are **off**; unordered-list indent must be **4 spaces**
    (`MD007.indent = 4`).
- Spell check: cspell with the dictionaries listed in
    [`.cspell.json`](.cspell.json). Project-specific terms go in
    [`.cspell/custom-words.txt`](.cspell/custom-words.txt) (kept
    sorted; `scripts/format.sh` re-sorts it).
- CI only spell-checks **changed** files (`incremental_files_only:
    true`).

### Schemas and generated code

JSON Schemas under [`code/sdk/schemas/`](code/sdk/schemas/) are the
source of truth for mandate and receipt shapes. The Pydantic classes
under
[`code/sdk/python/ap2/sdk/generated/`](code/sdk/python/ap2/sdk/generated/)
are derived from those schemas — do not edit the generated files
directly; update the schema and regenerate.

## CI gates

A PR must pass:

- **Lint Code Base** — `super-linter/slim@v8` over non-`samples`,
    non-`.github` files. Most language-specific validators are
    disabled; markdownlint and shellcheck are the active ones (see
    [`linter.yaml`](.github/workflows/linter.yaml)).
- **Check Spelling** — cspell on changed files.
- **Docs Build and Deploy** — `mkdocs build` runs if the PR touches
    `docs/`, `mkdocs.yml`, or `requirements-docs.txt`.
- **Conventional Commits** — PR title validation.

Run `bash scripts/format.sh` and `markdownlint` + `cspell` locally
before pushing to avoid round-trips.

## Things AI agents should *not* do

- Do **not** modify [`CHANGELOG.md`](CHANGELOG.md); it is generated
    by `release-please`.
- Do **not** edit files under `code/sdk/python/ap2/sdk/generated/`
    by hand — change the JSON schema and regenerate.
- Do **not** propose changes to the **normative specification**
    (the protocol itself). Those go through the FIDO Alliance, not
    this repository.
- Do **not** bump dependency pins inside `pyproject.toml` opportunistically;
    submit dependency updates as their own focused PR.
- Do **not** commit secrets, API keys, or `.env` files. The samples
    expect credentials via environment variables or a local `.env`
    that stays out of git.
- Do **not** push directly to `main`; always open a PR.

## Where to learn more

- Project overview and run instructions: [`README.md`](README.md).
- Contribution process and CLA: [`CONTRIBUTING.md`](CONTRIBUTING.md).
- Security policy: [`SECURITY.md`](SECURITY.md).
- Code of conduct: [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- SDK internals: [`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md).
- Live docs site: <https://ap2-protocol.org/>.
