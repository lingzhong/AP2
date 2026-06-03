#!/bin/bash
# Convenience wrapper to run the AP2 human-present sample with the x402
# payment method.
#
# Delegates to the shared cards/run.sh, which sets PAYMENT_METHOD=x402 and
# launches the Merchant, Credentials Provider, Merchant Payment Processor,
# and Shopping agents.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../../../../.." && pwd)"

cd "${REPO_ROOT}"
exec ./code/samples/python/scenarios/a2a/human-present/cards/run.sh --payment-method x402
