#!/bin/bash
# ---------------------------------------------------------------------------
# Convenience wrapper for the human-present x402 scenario.
#
# The cards/ scenario already implements the full launch sequence and accepts
# `--payment-method x402` to swap the credential type. This wrapper just
# resolves the repository root and delegates, so the x402 directory has a
# launcher consistent with its sibling scenarios.
#
# Usage: ./run.sh [extra args forwarded to cards/run.sh]   (run from anywhere)
# ---------------------------------------------------------------------------

set -eu

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../../../../.." && pwd)"
CARDS_RUN="${REPO_ROOT}/code/samples/python/scenarios/a2a/human-present/cards/run.sh"

if [ ! -x "${CARDS_RUN}" ]; then
  echo "Error: expected launcher not found or not executable: ${CARDS_RUN}" >&2
  exit 1
fi

cd "${REPO_ROOT}"
exec "${CARDS_RUN}" --payment-method x402 "$@"
