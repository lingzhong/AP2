#!/bin/bash
# Convenience wrapper for the human-present scenario using the x402 payment
# method. Delegates to the canonical human-present "cards" runner with the
# payment method overridden to x402, so a single launch script can serve both
# the sibling scenarios without duplicating setup logic.
#
# Usage: bash code/samples/python/scenarios/a2a/human-present/x402/run.sh
#
# May be invoked from any working directory; additional CLI arguments are
# forwarded to the underlying runner (e.g. a later --payment-method flag will
# override the x402 default).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../../../../.." && pwd)"
CARDS_RUNNER="$REPO_ROOT/code/samples/python/scenarios/a2a/human-present/cards/run.sh"

if [ ! -f "$CARDS_RUNNER" ]; then
  echo "Error: expected runner not found at $CARDS_RUNNER" >&2
  exit 1
fi

cd "$REPO_ROOT"
exec bash "$CARDS_RUNNER" --payment-method x402 "$@"
