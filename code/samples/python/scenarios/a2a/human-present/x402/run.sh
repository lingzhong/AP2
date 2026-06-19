#!/bin/bash
#
# Runs the human-present scenario with x402 as the payment method.
#
# This is a convenience wrapper around the shared cards/run.sh script, which
# already supports `--payment-method x402`. Any additional arguments are passed
# through to the underlying script.
#
# Run from the repository root:
#   bash code/samples/python/scenarios/a2a/human-present/x402/run.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec bash "${SCRIPT_DIR}/../cards/run.sh" --payment-method x402 "$@"
