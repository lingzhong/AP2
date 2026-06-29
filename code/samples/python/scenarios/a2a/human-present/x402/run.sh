#!/bin/bash

# Convenience wrapper for the human-present x402 scenario.
#
# The x402 scenario shares its agents and orchestration with the cards
# scenario; the only runtime difference is the active payment method. This
# script invokes the shared cards/run.sh launcher with --payment-method x402
# and forwards any additional arguments to it.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../../../../.." && pwd)"

CARDS_LAUNCHER="code/samples/python/scenarios/a2a/human-present/cards/run.sh"

cd "${REPO_ROOT}"
exec "${CARDS_LAUNCHER}" --payment-method x402 "$@"
