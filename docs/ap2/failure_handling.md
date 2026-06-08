# Failure Handling

This guide describes how AP2 participants — Shopping Agents, Merchants,
Credential Providers, and Merchant Payment Processors — should react when
something goes wrong during a transaction. It complements
[Flows](flows.md), which describe only the success path, and the
[Errors](agent_authorization.md#errors) defined in the Agent Authorization
Framework.

This document is non-normative. It collects recommended behavior so
implementations remain interoperable when the happy path breaks.

## Error Surfaces

AP2 already defines two surfaces for communicating failures:

- **Mandate Receipts** (Checkout Receipt JWT, Payment Receipt JWT) carry a
    `result` of `"success"` or `"error"`, with optional `error` and
    `error_description` fields. See
    [Action Authorization](agent_authorization.md#action-authorization).
- **Receipt error codes**, defined in
    [Errors](agent_authorization.md#errors):

    - `invalid_credential` — terminal; the Mandate failed verification.
    - `unresolved_constraint` — recoverable; the Verifier could not evaluate
        a Constraint. Used to fall back to a directly approved closed Mandate
        or another non-agentic flow.
    - `invalid_mandate` — terminal; the Mandate does not approve the
        requested action.
    - `mandates_not_supported` — recoverable; the Verifier does not accept
        Mandates for this action. Used to fall back to a non-agentic flow.

Implementations SHOULD reuse these codes rather than defining new ones for
the scenarios below.

## Recommended Behavior by Scenario

### 1. Merchant rejects the cart at checkout

Examples: an item is out of stock, the buyer's region is unsupported, or the
Merchant's own risk engine declines.

- **Merchant** returns a Checkout Receipt JWT with `result="error"`. Use
    `invalid_mandate` when the closed Checkout no longer maps to a cart the
    Merchant can fulfill (terminal). The `error_description` SHOULD identify
    the offending line items so the Agent can re-plan.
- **Shopping Agent** treats the error as terminal for this checkout
    attempt. It SHOULD:

    - Surface the rejection to the User if a Trusted Surface is available.
    - Optionally re-assemble the cart (e.g., remove or substitute the
        rejected items) and start a new Checkout. This produces a new
        Checkout JWT and a new Mandate; the original Mandate MUST NOT be
        re-presented.

### 2. Price drifts above the mandate's spend limit

Examples: the merchant re-prices the cart at checkout; shipping or tax push
the total above an open Mandate's `max_amount` Constraint.

- **Human Present**: the Trusted Surface displays the updated total and
    obtains fresh consent before signing the closed Mandate. There is no
    AP2-level failure — the User approves the new amount or aborts.
- **Human Not Present**: the Verifier (Merchant for Checkout, Credential
    Provider for Payment) MUST evaluate every Constraint on the open Mandate.
    If the closed Mandate exceeds an amount Constraint, the Verifier returns
    a Receipt with `result="error"` and `error="invalid_mandate"`.

    - The Shopping Agent MUST NOT retry with the same closed Mandate.
    - The Agent MAY fall back to a Human Present flow by surfacing the
        new total to the User and obtaining a directly approved closed
        Mandate, exactly as the Verifier's response to `unresolved_constraint`
        permits. See [Flows](flows.md) (introduction) for the fallback
        pattern.

### 3. Payment Service Provider declines

Examples: insufficient funds, fraud signals at the Network or Issuer, or
the Merchant Payment Processor cannot tokenize the selected instrument.

- **Credential Provider** or **Network** returns a Payment Receipt JWT
    with `result="error"`. Use `invalid_credential` when the instrument
    itself cannot be used (terminal). Use a Mandate-level code only when
    the Mandate itself is at fault.
- **Merchant Payment Processor** declines may be communicated via the
    Checkout Receipt the Merchant returns to the Shopping Agent.
- **Shopping Agent** SHOULD:

    - For terminal codes (`invalid_credential`, `invalid_mandate`):
        do not retry with the same instrument or Mandate. The Agent MAY
        prompt the User to pick a different instrument from the Credential
        Provider, producing a new Payment Mandate.
    - For recoverable codes (`mandates_not_supported`,
        `unresolved_constraint`): fall back to a directly approved
        Mandate (Human Present) for the same instrument.

When the Network or Credential Provider rejects an overlapping autonomous
Mandate to prevent double spend (see
[Security and Privacy Considerations](security_and_privacy_considerations.md)),
the Agent treats the rejection like any other terminal Receipt: it MUST
NOT release further closed Mandates against the same open Mandate until
the conflict is resolved.

### 4. Mandate expires mid-flow

A Mandate carries an expiry as part of its Constraints; a long checkout or
a paused Agent may push the closed Mandate's presentation past that bound.

- **Verifier** (Merchant or Credential Provider) MUST reject any Mandate
    whose effective time falls outside its constraints. The Receipt uses
    `result="error"` with `error="invalid_mandate"` — the Mandate no longer
    authorizes the action.
- **Shopping Agent** treats expiry as terminal for the specific Mandate.
    The Agent MUST NOT re-present the expired Mandate. It SHOULD either:

    - Re-enter Phase 1 of the flow and obtain a fresh closed Mandate
        from the Trusted Surface (Human Present), or
    - Request a new open Mandate from the User if the previous open
        Mandate has also expired (Human Not Present).

- Where the duration of active Mandates can be configured, see
    [Mandate Management](implementation_considerations.md#mandate-management)
    for guidance on keeping windows short to limit this failure mode.

## Choosing Between Retry, Re-Confirm, and Abort

The following table summarizes when an Agent SHOULD retry automatically,
re-confirm with the User, or abort.

| Error code               | Class       | Recommended Agent action                          |
|--------------------------|-------------|---------------------------------------------------|
| `invalid_credential`     | Terminal    | Abort the Mandate; offer a different instrument.  |
| `invalid_mandate`        | Terminal    | Abort the Mandate; re-enter Phase 1 if eligible.  |
| `unresolved_constraint`  | Recoverable | Fall back to a directly approved closed Mandate.  |
| `mandates_not_supported` | Recoverable | Fall back to a non-agentic flow.                  |

The Agent MUST NOT retry a terminal failure with the same Mandate. The
Agent MUST NOT release an additional overlapping Mandate against the same
open Mandate before receiving a rejection Receipt for the previous one;
see [Agent Key](implementation_considerations.md#agent-key) and the autonomous
double-spend rules in
[Security and Privacy Considerations](security_and_privacy_considerations.md).

## Surfacing Failures to the User

The Shopping Agent SHOULD surface failures to the User whenever further
action depends on a human choice — selecting a different instrument,
approving a higher total, or accepting a substitute item. The Trusted
Surface is the recommended channel for any choice that requires
authentication or consent, mirroring its role in the success flow.

For failures that are silent (e.g., the Agent autonomously decides to
substitute an item within Mandate Constraints), the Agent SHOULD still
record the event for the User to review through whatever Mandate
management mechanism the Agent exposes.
