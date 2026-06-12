# AGENTS.md

Guidance for AI coding assistants (Claude Code, Gemini CLI, Cursor, etc.)
working in this repository. Human contributors should also find it useful —
it captures the things you usually learn only after a few wrong turns.

If you maintain a custom agent rules file (`CLAUDE.md`, `GEMINI.md`,
`.cursorrules`, etc.), point it at this document rather than duplicating
the contents.

## TL;DR

- Python 3.11+, managed with [`uv`](https://docs.astral.sh/uv/).
- Tests live next to the code as `*_tests.py` (note the plural suffix);
  run them with `uv run pytest`.
- Linting is enforced in CI via super-linter, cspell, and a conventional
  commit check on the PR title. Format locally with
  `bash scripts/format.sh`.
- Do not hand-edit anything under
  [`code/sdk/python/ap2/sdk/generated/`](code/sdk/python/ap2/sdk/generated/) —
  it is regenerated from the JSON schemas.
- Sample scenarios are launched via `bash code/samples/python/scenarios/.../run.sh`
  from the repo root.

## Repository orientation

Top-level layout (see [`README.md`](README.md) for the full description):

- [`docs/`](docs/) — specification, FAQ, glossary, MkDocs sources.
- [`code/sdk/`](code/sdk/) — the AP2 SDK.
    - [`code/sdk/python/ap2/models/`](code/sdk/python/ap2/models/) —
      hand-written Pydantic models.
    - [`code/sdk/python/ap2/sdk/`](code/sdk/python/ap2/sdk/) — runtime
      SDK: `MandateClient`, `ReceiptClient`, SD-JWT / KB-JWT helpers,
      chain verification.
    - [`code/sdk/python/ap2/sdk/generated/`](code/sdk/python/ap2/sdk/generated/) —
      **auto-generated**. Do not edit; regenerate instead.
    - [`code/sdk/python/ap2/tests/`](code/sdk/python/ap2/tests/) — SDK
      unit tests.
    - [`code/sdk/schemas/`](code/sdk/schemas/) — canonical JSON schemas
      (AP2 + UCP) and the `generate.py` script that produces the Pydantic
      models above.
- [`code/samples/`](code/samples/) — reference implementations.
    - [`python/src/roles/`](code/samples/python/src/roles/) — individual
      role agents (merchant, credentials provider, payment processor,
      shopping agent, etc.).
    - [`python/src/common/`](code/samples/python/src/common/) — shared
      A2A client, message builders, server bootstrap.
    - [`python/scenarios/`](code/samples/python/scenarios/) — runnable
      end-to-end flows, each with a `README.md` and a `run.sh`.
    - [`go/`](code/samples/go/) — Go reference roles.
    - [`android/`](code/samples/android/) — Android shopping assistant.
    - [`certs/`](code/samples/certs/) — test CA and leaf certificates
      used by the SD-JWT trust paths.
- [`code/web-client/`](code/web-client/) — Vite + React demo UI.

The SDK is a library; samples depend on it. Do not import from
`code/samples/...` inside `code/sdk/...`.

## Prerequisites

| Surface | Toolchain |
| --- | --- |
| Python SDK & samples | Python 3.11+, [`uv`](https://docs.astral.sh/uv/) |
| Go samples | Go 1.24+ (see [`code/samples/go/go.mod`](code/samples/go/go.mod)) |
| Web client | Node.js 20+, npm |
| Android sample | Android Studio, JDK 17+ |
| Docs site | Python 3.13 in CI, MkDocs (see [`requirements-docs.txt`](requirements-docs.txt)) |

You also need either a Google AI Studio API key or Vertex AI credentials
to actually run a scenario — set `GOOGLE_API_KEY` or the Vertex AI trio
(`GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT`,
`GOOGLE_CLOUD_LOCATION`) in your shell or a repo-root `.env` file. See
the [Quickstart in the root README](README.md#setup) for details.

## Setting up the Python environment

From the repository root:

```sh
uv venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\activate           # Windows PowerShell
uv pip install -e .
uv sync --package ap2-samples
```

`uv` resolves the workspace declared in
[`pyproject.toml`](pyproject.toml). The `ap2-samples` package lives at
[`code/samples/python/pyproject.toml`](code/samples/python/pyproject.toml)
and depends on the root `ap2` package.

## Running a scenario

Every scenario follows the same shape: a `run.sh` boots all background
agents on fixed ports, then opens the shopping-agent web UI. Run scripts
must be invoked from the repo root.

```sh
# Human-present card payment (the canonical demo)
bash code/samples/python/scenarios/a2a/human-present/cards/run.sh

# Human-not-present card payment
bash code/samples/python/scenarios/a2a/human-not-present/cards/run.sh

# Human-not-present x402 payment (optionally broadcast on chain)
bash code/samples/python/scenarios/a2a/human-not-present/x402/run.sh \
    --enable_broadcast_on_chain
```

Each scenario's `README.md` is the source of truth for what it does and
which ports it uses. The scripts write per-agent logs into `.logs/` and
shared state into `.temp-db/`.

## Testing

Test files use the **plural** suffix `*_tests.py`, configured in
[`pyproject.toml`](pyproject.toml):

```toml
[tool.pytest.ini_options]
python_files = ["*_tests.py"]
```

Common commands:

```sh
uv run pytest                                       # everything
uv run pytest code/sdk/python/ap2/tests/            # SDK only
uv run pytest code/sdk/python/ap2/tests/mandate_wrapper_tests.py
uv run pytest -k mandate_chain                      # by keyword
```

Shared fixtures (signing keys, sample mandates) live in
[`code/sdk/python/ap2/tests/conftest.py`](code/sdk/python/ap2/tests/conftest.py).
The ruff per-file ignores in [`.ruff.toml`](.ruff.toml) allow assertions,
private-member access, and long lines inside `*_tests.py` — use them
freely in tests, not in library code.

For Go samples, run `go test ./...` from `code/samples/go/`.

## Linting and formatting

CI runs three checks against pull requests:

1. **super-linter** ([`.github/workflows/linter.yaml`](.github/workflows/linter.yaml)) —
   Markdown, YAML, JSON, shell, etc. Python linters are intentionally
   disabled here because ruff is handled locally. Files under
   `.github/`, `.vscode/`, and `code/samples/` are excluded from
   super-linter; that exclusion is a CI scope choice, not a license to
   skip formatting locally.
2. **cspell** ([`.github/workflows/spellcheck.yaml`](.github/workflows/spellcheck.yaml)) —
   runs on changed files only. Config in
   [`.cspell.json`](.cspell.json); project-specific allowlist in
   [`.cspell/custom-words.txt`](.cspell/custom-words.txt). Add genuinely
   new product or protocol terms there (alphabetically sorted; the
   format script will re-sort for you).
3. **Conventional commits**
   ([`.github/workflows/conventional-commits.yml`](.github/workflows/conventional-commits.yml)) —
   validates the **PR title**, not individual commits.

Format everything locally before pushing:

```sh
bash scripts/format.sh                  # only files changed vs origin/main
bash scripts/format.sh --all            # all tracked Python files
bash scripts/format.sh --unsafe-fixes   # allow ruff's unsafe auto-fixes
```

The script runs `markdownlint --fix` on `docs/`, `shfmt -w` on shell
scripts, then `autoflake` + `ruff check --fix-only` + `ruff format` on
the Python files in scope. It installs `markdownlint-cli` globally via
`npm` if it is missing.

Ruff configuration is in [`.ruff.toml`](.ruff.toml):

- Line length 80 (Google Python Style Guide).
- Target version `py312`.
- The generated SDK directory is excluded from linting.
- `*_tests.py` and `__init__.py` have additional relaxations.

## Regenerating SDK models from schemas

When a JSON schema in [`code/sdk/schemas/`](code/sdk/schemas/) changes,
regenerate the Pydantic models:

```sh
uv run --with datamodel-code-generator python3 code/sdk/schemas/generate.py
```

The output overwrites
[`code/sdk/python/ap2/sdk/generated/`](code/sdk/python/ap2/sdk/generated/).
Commit the regenerated files in the same PR as the schema change so the
two stay in lockstep.

## Commit and pull request conventions

- **PR title** must match [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`, optionally
  with a scope, e.g. `feat(receipt): ...`). The semantic-pull-request
  action enforces this.
- Individual commit messages are *not* enforced, but matching the PR
  title makes squashing cleaner. Recent history (`git log --oneline`)
  is a good reference.
- Sign the
  [Google CLA](https://cla.developers.google.com/) before your first PR;
  see [`CONTRIBUTING.md`](CONTRIBUTING.md).
- Releases are automated by
  [release-please](.github/workflows/release-please.yml); do not bump
  versions by hand.

## Web client

Stack: Vite, React, TypeScript, ESLint, Sass.

```sh
cd code/web-client
npm install
npm run dev        # local dev server
npm run build      # production build
npm run lint       # ESLint
npm run lint:fix   # ESLint with auto-fix
```

## Documentation site

The MkDocs site is built from [`docs/`](docs/) using
[`mkdocs.yml`](mkdocs.yml) and the deps in
[`requirements-docs.txt`](requirements-docs.txt).

```sh
pip install -r requirements-docs.txt
mkdocs serve     # http://127.0.0.1:8000
mkdocs build     # what CI runs on PRs that touch docs/
```

The deploy step in
[`.github/workflows/docs.yml`](.github/workflows/docs.yml) only runs on
`google-agentic-commerce/AP2` itself, so PRs from forks will only
exercise the build step.

## Things to avoid

- **Editing generated code by hand.** Anything under
  `code/sdk/python/ap2/sdk/generated/` is reproduced from the JSON
  schemas. Change the schema and rerun `generate.py`.
- **Mixing SDK and sample changes carelessly.** The SDK is published
  separately; samples can break against an older SDK if you push
  combined changes without thinking about ordering.
- **Skipping CI by bypassing hooks.** There are no required local
  hooks, but `scripts/format.sh` exists for a reason — run it.
- **Adding broad cspell exceptions.** Prefer adding the exact term to
  [`.cspell/custom-words.txt`](.cspell/custom-words.txt) over loosening
  the config.
- **Hardcoding API keys or credentials.** Use `.env` (which is
  gitignored) or environment variables, never commit secrets.
- **Renaming `*_tests.py` to `test_*.py`.** Pytest is configured for the
  former; the latter will be silently skipped.

## Where to ask for help

- Specification questions, protocol-level discussion: open a GitHub
  Discussion or comment on the relevant issue under
  [google-agentic-commerce/AP2](https://github.com/google-agentic-commerce/AP2/issues).
- Security issues: see [`SECURITY.md`](SECURITY.md).
- Code of conduct: see [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
