# AGENTS.md

Repository guide for AI coding agents (and humans on first contact).

This file follows the [AGENTS.md](https://agents.md) convention and is read
by tools such as Gemini, Cursor, and OpenAI Codex. Keep it concise and
factual — it is meant as a runbook, not a tutorial.

## Project overview

AP2 (Agent Payments Protocol) is a protocol for authorizing payments made
by AI agents on behalf of users. It is built around three signed
"mandates" — Intent, Cart, and Payment — exchanged across roles
(Shopping Agent, Merchant, Credentials Provider, Payment Processor) using
SD-JWT / KB-JWT credential chains.

The core specification has been donated to the FIDO Alliance. **This
repository accepts contributions to the samples and SDK only** — see
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Repository layout

- [`docs/`](docs/) — protocol specification, flow diagrams, FAQ, and
  MkDocs sources. Published via the `docs.yml` workflow.
- [`code/sdk/`](code/sdk/) — the AP2 SDK.
    - [`code/sdk/python/ap2/`](code/sdk/python/ap2/) — Python runtime
      (Pydantic models, SD-JWT / KB-JWT primitives, mandate facade).
    - [`code/sdk/schemas/`](code/sdk/schemas/) — canonical JSON Schemas.
- [`code/samples/`](code/samples/) — reference implementations and
  end-to-end scenarios.
    - [`code/samples/python/`](code/samples/python/) — Python roles and
      scenarios (`scenarios/a2a/human-present/...`,
      `scenarios/a2a/human-not-present/...`).
    - [`code/samples/go/`](code/samples/go/) — Go roles and scenarios.
    - [`code/samples/android/`](code/samples/android/) — Android shopping
      agent scenarios (e.g. Digital Payment Credentials).
    - [`code/samples/certs/`](code/samples/certs/) — test certificates
      shared across samples.
- [`code/web-client/`](code/web-client/) — Vite + React demo client.
- [`scripts/format.sh`](scripts/format.sh) — repository-wide formatter
  (markdown, shell, Python via `ruff`).
- [`.github/workflows/`](.github/workflows/) — CI: super-linter,
  cspell, conventional-commits PR title check, MkDocs build,
  release-please.

## Prerequisites

- Python 3.11+ (SDK and samples; `pyproject.toml` pins
  `requires-python = ">=3.11"`).
- [`uv`](https://docs.astral.sh/uv/) for Python dependency and
  virtual-env management.
- Go 1.22+ for the Go samples.
- Node.js 20+ and `npm` for the web client.
- Android Studio for the Android sample (only if you touch
  `code/samples/android/`).
- A Google API key from [Google AI Studio](https://aistudio.google.com/apikey)
  or Vertex AI Application Default Credentials.

## Environment setup

Put credentials in a `.env` file at the repository root. The Python
samples and the SDK both read it.

```sh
# Option 1 — API key
GOOGLE_API_KEY=your_key

# Option 2 — Vertex AI
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=global
```

Some scenarios read additional variables from a `.env` inside the
scenario directory; see the per-scenario `README.md`.

## Common commands

### Python (SDK + samples)

```sh
# Install the SDK as an editable package (from the repo root).
uv pip install -e .

# Run a scenario. Each script provisions its own uv environment and
# starts every role/agent it needs.
bash code/samples/python/scenarios/a2a/human-present/cards/run.sh
bash code/samples/python/scenarios/a2a/human-not-present/cards/run.sh

# Run the SDK tests (pytest discovers files matching *_tests.py).
uv run pytest code/sdk/python/ap2/tests
```

### Go samples

```sh
cd code/samples/go
make fmt    # gofmt
make lint   # go vet (see Makefile)
make test   # go test ./...
make build  # build all agent binaries into ./bin
```

### Web client

```sh
cd code/web-client
npm install
npm run dev      # local dev server (Vite)
npm run build    # type-check + production build
npm run lint     # ESLint
```

### Documentation

```sh
pip install -r requirements-docs.txt
mkdocs serve     # preview at http://127.0.0.1:8000
mkdocs build     # what CI runs on PRs that touch docs/
```

### Formatting and linting (repo-wide)

```sh
# Format markdown, shell, and changed Python files.
bash scripts/format.sh

# Format every tracked Python file instead of just the diff.
bash scripts/format.sh --all
```

CI runs [super-linter](https://github.com/super-linter/super-linter) on
each PR. The active checks and exclusions are defined in
[`.github/workflows/linter.yaml`](.github/workflows/linter.yaml);
markdownlint rules live in
[`.github/linters/.markdownlint.json`](.github/linters/.markdownlint.json).
Spell-checking is enforced by `cspell` against the dictionaries listed
in [`.cspell.json`](.cspell.json) plus
[`.cspell/custom-words.txt`](.cspell/custom-words.txt). Add new
project-specific terms to `custom-words.txt` (sorted; `scripts/format.sh`
sorts it for you).

## Coding conventions

### Python

- Google Python Style Guide. Enforced via `ruff` —
  see [`.ruff.toml`](.ruff.toml).
- 80-column line length, 4-space indent, `target-version = py312`.
- Tests are named `*_tests.py` (configured under `[tool.pytest.ini_options]`
  in [`pyproject.toml`](pyproject.toml)).
- Generated code under `code/sdk/python/ap2/sdk/generated/` is excluded
  from ruff — do not edit by hand; regenerate from the JSON Schemas.

### Go

- Standard `gofmt` / `go vet`. Run `make fmt && make lint` before
  pushing.
- Module path and layout follow the README in `code/samples/go/`.

### Markdown and prose

- `markdownlint` with the config above. `MD013` (line length) and
  `MD033` (inline HTML) are disabled; most other defaults apply.
- New product names, vendors, or jargon must either be in one of the
  cspell dictionaries already enabled or added to
  `.cspell/custom-words.txt`.

### Commits and PR titles

- The repository uses
  [Conventional Commits](https://www.conventionalcommits.org). The
  `conventional-commits.yml` workflow validates **PR titles** (not
  individual commit messages). Common prefixes used here:
  `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`,
  with optional scope, e.g. `feat(samples):`, `fix(web-client):`,
  `docs(spec):`.
- Releases are automated through `release-please` against `main`.

## Contribution scope

Per [`CONTRIBUTING.md`](CONTRIBUTING.md):

- **In scope:** changes to `code/samples/`, `code/sdk/`,
  `code/web-client/`, `docs/`, tooling, CI, and supporting scripts.
- **Out of scope:** changes to the core specification semantics — those
  are now handled at the FIDO Alliance. Editorial fixes to
  `docs/specification/` (typos, dead links, clarifications) are still
  welcome.
- All contributors must sign the
  [Google CLA](https://cla.developers.google.com/) before a PR can be
  merged.

## Where to look for examples

- New end-to-end Python flow → copy and adapt the closest scenario
  under `code/samples/python/scenarios/a2a/`. Each scenario has a
  `README.md` and a `run.sh` that boots every agent it needs.
- New role implementation → start from
  `code/samples/python/src/roles/` (shopping agent, merchant,
  credentials provider, payment processor).
- Mandate types and SD-JWT / KB-JWT usage → see
  [`code/sdk/python/ap2/sdk/README.md`](code/sdk/python/ap2/sdk/README.md)
  and the tests in `code/sdk/python/ap2/tests/`.
- Go agent → mirror an existing entry point under
  `code/samples/go/cmd/`.

## Things to double-check before opening a PR

1. The change is in scope (samples / SDK / docs / tooling).
2. `scripts/format.sh` ran cleanly and you committed the result.
3. Tests pass: `uv run pytest code/sdk/python/ap2/tests` for the SDK;
   `make test` inside `code/samples/go/` for Go.
4. If you touched `docs/`, `mkdocs.yml`, or `requirements-docs.txt`,
   `mkdocs build` succeeds locally.
5. The PR title is a Conventional Commit (`feat(...)`, `fix(...)`,
   `docs(...)`, …).
6. New jargon was added to `.cspell/custom-words.txt`.
7. You have signed the Google CLA.
