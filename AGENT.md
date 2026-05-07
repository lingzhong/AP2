# AGENT.md

Onboarding guide for AI coding agents (Gemini CLI, Cursor, Claude Code,
OpenAI Codex, etc.) and their human operators contributing to the
**Agent Payments Protocol (AP2)** repository.

This file follows the vendor-neutral [agents.md](https://agents.md/)
convention. Tools that read other names (`GEMINI.md`, `CLAUDE.md`, …)
should treat this file as the source of truth and either symlink to it
or read it directly.

## Project overview

AP2 is an open protocol for delegating payment authority from a user to
an AI agent through cryptographically verifiable **mandates**
(SD-JWT / KB-JWT credentials). The core specification has been donated
to the FIDO Alliance; this repository hosts the reference SDK and
sample implementations.

What lives here:

- A Python **SDK** for issuing, presenting, and verifying mandates and
  receipts.
- **Reference samples** in Python, Go, and Android demonstrating
  end-to-end shopping and payment flows.
- The published **specification, schemas, and docs**.

What does **not** live here: the protocol specification itself evolves
inside FIDO. Open spec-level proposals as issues for discussion before
sending PRs.

## Repository map

```text
AP2/
├── docs/                 # Spec, flows, FAQ, glossary (MkDocs site)
│   ├── ap2/              # Specification and design docs
│   └── *.md              # Top-level pages (overview, faq, glossary)
├── code/
│   ├── sdk/
│   │   ├── python/ap2/   # The `ap2` Python package (importable)
│   │   │   ├── models/   # Pydantic models (cart, mandate, payment_request)
│   │   │   ├── sdk/      # Runtime: SD-JWT, mandate chains, receipts
│   │   │   │   └── generated/   # Auto-generated; do NOT edit by hand
│   │   │   ├── schemas/  # Canonical JSON Schemas
│   │   │   └── tests/    # `*_tests.py` (note plural)
│   │   └── schemas/      # Cross-language schema artifacts
│   ├── samples/
│   │   ├── python/       # Roles + scenarios (uv workspace member)
│   │   │   ├── src/roles/    # merchant, credentials_provider, shopping_agent, …
│   │   │   └── scenarios/    # Runnable demos with `run.sh`
│   │   ├── go/           # Go reference servers and scenarios
│   │   ├── android/      # Shopping assistant app + DPC scenario
│   │   └── certs/        # Test CA / leaf certs for SD-JWT trust
│   └── web-client/       # Vite + React + TypeScript demo UI
├── scripts/format.sh     # Repo-wide formatter (markdown, shell, Python)
├── .github/
│   ├── workflows/        # CI: linter, spellcheck, conventional-commits, docs
│   ├── linters/          # markdownlint config used by super-linter
│   └── PULL_REQUEST_TEMPLATE.md
├── .ruff.toml            # Ruff config (Google Python Style Guide)
├── .cspell.json          # Spell-check config and dictionaries
├── .cspell/custom-words.txt   # Allowlist; keep sorted (format.sh sorts it)
├── pyproject.toml        # Root Python project (`ap2` package)
└── mkdocs.yml            # Docs site config
```

Future language SDKs (Go, JS, …) should land as siblings under
`code/sdk/`.

## Setup

### Prerequisites

- **Python 3.11+** (the SDK targets `py312` for lint).
- **[`uv`](https://docs.astral.sh/uv/getting-started/installation/)**
  for Python dependency management.
- **Node.js 20+** for the web client and markdown tooling.
- **Go 1.22+** for `code/samples/go/`.
- **Android Studio / JDK 17** for `code/samples/android/`.
- **`shfmt`** for shell formatting (optional; `format.sh` skips it
  with a warning if absent).

### Authenticating to a Gemini model

The samples call Gemini. Choose one:

```sh
# Option A: Google AI Studio API key (development)
export GOOGLE_API_KEY='your_key'

# Option B: Vertex AI (production)
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT='your-project-id'
export GOOGLE_CLOUD_LOCATION='global'
gcloud auth application-default login
```

Either form works as `export` lines or as a `.env` file at the repo
root.

### Running a scenario

From the repo root, invoke the scenario's `run.sh`. Example:

```sh
bash code/samples/python/scenarios/a2a/human-present/cards/run.sh
```

`run.sh` provisions a virtualenv via `uv`, starts the role agents in
the background, logs to `.logs/`, and prints the Shopping Agent URL.

## Build, lint, and test commands

Run these from the repo root.

```sh
# Install the SDK in editable mode for local development.
uv pip install -e .

# Run the SDK test suite (pytest convention is `*_tests.py`, plural).
uv run pytest code/sdk/python/ap2/tests

# Format Python, shell, and markdown (touches only changed files by
# default; pass --all to format every tracked Python file).
bash scripts/format.sh

# Lint Python only (what CI's Ruff checks would catch).
uv run ruff check .
uv run ruff format --check .

# Markdown lint (matches CI's super-linter rules).
npx markdownlint-cli '**/*.md' \
  --config .github/linters/.markdownlint.json \
  --ignore node_modules --ignore code/samples

# Spell-check (matches the `cspell-action` step).
npx cspell --no-progress --gitignore '**/*.md' '**/*.py'
```

### Web client

```sh
cd code/web-client
npm ci
npm run dev      # Vite dev server
npm run lint     # Biome
npm run build
```

### Go samples

```sh
cd code/samples/go
make test
```

## Code style

### Python

- The `.ruff.toml` config encodes the
  [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html):
  80-column lines, 4-space indent, single quotes for inline strings,
  double quotes for docstrings, Google-style docstrings, absolute
  imports only (`flake8-tidy-imports.ban-relative-imports = "all"`).
- Selected rule families are broad: `E`, `W`, `F`, `I`, `D`, `N`, `UP`,
  `ANN`, `A`, `B`, `C4`, `ISC`, `T20`, `SIM`, `PTH`, `PL`, `PIE`,
  `RUF`, `RET`, `SLF`, `TID`, `YTT`, `TD`. Read `.ruff.toml` for the
  current ignore list before silencing a rule.
- Tests follow the `*_tests.py` (plural) suffix and live next to the
  package they cover (e.g. `code/sdk/python/ap2/tests/`).
- **Do not edit `code/sdk/python/ap2/sdk/generated/`.** Those files
  are generated from `code/sdk/python/ap2/schemas/`; regenerate via
  the schema generator instead.

### Shell

- Shell scripts are formatted by `shfmt`; CI's super-linter runs
  `shellcheck` with `-e SC1091 -e 2086`.

### Markdown

- Configured by `.github/linters/.markdownlint.json`. Notable
  relaxations: `MD013` (line length) and `MD024` (duplicate headings)
  are disabled; `MD007` requires 4-space list indents.
- Use fenced code blocks **with a language tag** (`MD040`).
- Run `bash scripts/format.sh` before committing — it auto-fixes most
  markdown issues via `markdownlint --fix`.

### Spelling (cspell)

- New domain words (PSP names, crypto terms, payment networks) belong
  in `.cspell/custom-words.txt`. Keep the file sorted; `format.sh`
  sorts it on each run.
- `cspell` runs in **case-sensitive** mode — match casing exactly.

## Commit and PR conventions

1. **Conventional Commits.** PR titles must match
   [conventionalcommits.org](https://www.conventionalcommits.org/).
   Common types in this repo: `feat`, `fix`, `docs`, `chore`,
   `style`, `ci`, `refactor`, `test`. Optional scope in parens, e.g.
   `feat(samples): add crypto-solana scenario`.
   The PR title is validated by `.github/workflows/conventional-commits.yml`;
   individual commits are not validated (`validateSingleCommit: false`).
2. **CLA.** First-time contributors must sign the
   [Google CLA](https://cla.developers.google.com/). The CLA bot will
   prompt on the PR.
3. **Reference the issue.** Use `Fixes #<n>` in the PR description so
   release-please and the issue tracker stay in sync.
4. **Keep PRs focused.** Spec changes, sample changes, and SDK changes
   are easier to review separately.
5. **CI must pass.** Required checks: linter (super-linter), spell
   check (cspell-action), conventional-commits, and docs build when
   `docs/` files change.
6. **Reviewers** are drawn from `@google-agentic-commerce/google-payments-swe`
   per `.github/CODEOWNERS`.
7. **Release notes.** `release-please` watches the `docs/` path;
   user-facing doc changes flow into the next release automatically.

## Common tasks for agents

### Add a new sample scenario

1. Create `code/samples/python/scenarios/<flow>/<scenario>/` with a
   `README.md` and an executable `run.sh`.
2. Reuse the existing roles under `code/samples/python/src/roles/`
   when possible; only add a new role if the scenario truly needs one.
3. Test that `bash code/samples/python/scenarios/<flow>/<scenario>/run.sh`
   starts cleanly from the repo root.
4. Link the new scenario from the parent flow's README and from the
   top-level `README.md` if it represents a new flow class.

### Add a Pydantic model or schema

1. Edit the canonical schema in `code/sdk/python/ap2/schemas/`.
2. Regenerate Pydantic models into
   `code/sdk/python/ap2/sdk/generated/`. Do not hand-edit generated
   files.
3. Wrap the model in a hand-written facade under
   `code/sdk/python/ap2/models/` or `code/sdk/python/ap2/sdk/`.
4. Add `*_tests.py` next to the change.

### Update documentation

1. Edit pages under `docs/`. The MkDocs config is `mkdocs.yml`.
2. Verify locally with `pip install -r requirements-docs.txt && mkdocs serve`.
3. The `docs.yml` workflow validates the build on PRs touching
   `docs/`.

## Security

- Never check in real API keys, certificates, or service-account
  credentials. The certs under `code/samples/certs/` are deliberately
  test-only.
- Report security issues per `SECURITY.md` rather than opening a
  public issue.
- Mandate verification depends on the trust roots in
  `code/samples/certs/`. Do not weaken trust checks to make tests
  pass — extend the test fixtures instead.

## What to do when stuck

- Read the FAQ (`docs/faq.md`) and the spec
  (`docs/ap2/specification.md`).
- Check the SDK README at
  `code/sdk/python/ap2/sdk/README.md` for the SD-JWT / mandate-chain
  primitives.
- Search existing issues and PRs before opening a new one — many
  proposals are already in flight.
- For protocol-level questions, prefer opening an issue (or
  participating in the FIDO group) over sending a speculative PR.
