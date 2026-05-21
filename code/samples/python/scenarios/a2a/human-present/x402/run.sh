#!/bin/bash

# Launch the human-present flow using the x402 payment method.
#
# The human-present card and x402 scenarios share the same orchestration
# script. This wrapper delegates to it with the x402 payment method so the
# scenario can be started directly from this directory.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../../../../.." && pwd)"

cd "$REPO_ROOT"
exec code/samples/python/scenarios/a2a/human-present/cards/run.sh --payment-method x402
