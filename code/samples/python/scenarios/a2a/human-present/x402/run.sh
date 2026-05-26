#!/bin/bash

# Runs the human-present scenario with PAYMENT_METHOD=x402.
# Delegates to the cards scenario's run.sh, which orchestrates the same set
# of agents and switches behavior based on the PAYMENT_METHOD variable.
# See README.md in this directory for scenario details.

# Exit immediately if any command exits with a non-zero status.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../../../../.." && pwd)"

cd "$REPO_ROOT"
exec bash "code/samples/python/scenarios/a2a/human-present/cards/run.sh" \
  --payment-method x402
