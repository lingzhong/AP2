# Failure Handling and Mandate Constraint Enforcement

This page is implementation guidance for sample agents and SDK users. It is
non-normative: the wire-level error codes referenced here are defined in
[Agent Authorization Framework](agent_authorization.md). The aim is to give
implementers a single place to reason about what each role does when a flow
does not follow the success path.

## Why Failure Handling Matters

A signed Mandate captures what the User authorized. The protocol's trust
properties only hold while every step a Shopping Agent takes remains within
those constraints. When a Merchant rejects part of a cart, when a price drifts,
when a Payment Service Provider declines, or when a Mandate expires mid-flow,
the Agent has to decide between three options without breaking that bound:

- retry the same step,
- prompt the User to widen or replace the Mandate, or
- revoke the Mandate and stop.

The wrong choice here leaks user intent: a silent retry can pay more than the
User approved, and an automatic Mandate expansion turns the Agent from a
delegate into the authorizer.

## Common Failure Scenarios

The scenarios below cover the four cases most sample developers run into. Each
maps to an error code already defined in the
[Agent Authorization Framework Errors](agent_authorization.md#errors) section
or to a Receipt with `result: "error"`.

### Merchant Rejects Part of the Cart

The Merchant has accepted the CartMandate Content but cannot fulfill one or
more line items (out of stock, region-restricted, fraud signal).

- **Detection.** The Merchant returns an error Checkout Receipt, or omits the
  item from the proposed Cart before signing the CartMandate.
- **Where to handle.** Shopping Agent, before requesting Trusted Surface
  approval of the closed CartMandate.
- **Recommended action.** Re-shop the missing item against the IntentMandate
  constraints. If a substitute satisfies the IntentMandate without exceeding
  the price bound, propose it as a new CartMandate Content. Otherwise return
  to the User with the original IntentMandate intact.

### Price Drifts Above the Mandate Limit

The proposed Cart total, after taxes and shipping, is higher than the
`spend_constraint` recorded in the IntentMandate.

- **Detection.** Shopping Agent compares the Cart total against the
  IntentMandate spend bound before signing. A downstream Verifier returning
  `unresolved_constraint` indicates the same condition was caught later in
  the chain.
- **Where to handle.** Shopping Agent for proactive checks; Credential
  Provider or Merchant Payment Processor for defense in depth.
- **Recommended action.** Do not silently sign a CartMandate over the limit.
  Return to the User with the new total and ask for a fresh IntentMandate
  that covers it. Treat repeated upward drift on the same merchant as a
  signal to abandon the flow.

### Payment Declines

The Merchant Payment Processor or downstream network returns a decline after a
valid PaymentMandate has been presented.

- **Detection.** Payment Receipt with `result: "error"` and an error code
  surfaced by the Payment Service Provider, or a transport-level failure
  from the Credential Provider.
- **Where to handle.** Shopping Agent, coordinating with the Credential
  Provider.
- **Recommended action.** Retry only when the decline is transient (network
  timeout, soft decline with a retry hint). For hard declines, prompt the
  User to pick a different payment method; reuse the existing CartMandate
  when re-presenting against the new instrument so the purchase intent does
  not silently change.

### Mandate Expires During a Multi-Step Flow

A long-running flow (negotiation, OTP wait, asynchronous fulfillment) outlives
the `intent_expiry` or PaymentMandate validity window.

- **Detection.** Verifier returns `invalid_mandate`, or the Shopping Agent
  detects the expiry locally before presenting.
- **Where to handle.** Shopping Agent should check expiries before every
  presentation; Merchant and Credential Provider MUST reject expired
  Mandates.
- **Recommended action.** Do not extend a Mandate by re-signing the same
  payload with a new timestamp. Treat expiry as a terminal state for that
  Mandate, return the original constraints to the User, and obtain a fresh
  Mandate through the Trusted Surface.

## Validating Constraints Before Acting

A Shopping Agent should treat constraint validation as a precondition for
every external step, not as a one-time check.

- Before requesting a CartMandate signature, verify that the proposed Cart
  is consistent with the IntentMandate (item match, spend bound, expiry,
  merchant allow list if present).
- Before presenting a PaymentMandate, verify that the bound CartMandate hash
  matches the Cart that was actually approved and that neither Mandate has
  expired.
- Before retrying after a failure, re-run the same checks against the
  response. A retry that succeeds against a quietly mutated Cart is worse
  than the original failure.

Verifiers (Merchants, Merchant Payment Processors, Credential Providers) MUST
perform their own checks regardless of what the Shopping Agent did. The errors
in [Agent Authorization Framework Errors](agent_authorization.md#errors) are
how those checks surface to the rest of the chain.

## Decision Framework: Retry, Prompt, or Revoke

The table below gives a default mapping from the standard error codes to the
recommended Shopping Agent behavior. Implementers are free to be stricter, but
should not be more permissive.

| Error                    | Default Action                   | Notes                                                                                                                                    |
| ------------------------ | -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `invalid_credential`     | Stop and surface to the User.    | Terminal. The Mandate or its chain failed verification; do not retry the same Mandate.                                                   |
| `unresolved_constraint`  | Prompt the User.                 | Fall back to a directly approved closed Mandate, or step out of the autonomous flow.                                                     |
| `invalid_mandate`        | Stop and surface to the User.    | Terminal for that Mandate. Acquire a fresh Mandate before continuing.                                                                    |
| `mandates_not_supported` | Fall back to a non-agentic flow. | The counterparty does not support Mandate-based authorization at all.                                                                    |
| Transport / timeout      | Retry with backoff (bounded).    | Retry the same payload only. If the Mandate has expired during the wait, treat as `invalid_mandate`.                                     |
| Soft payment decline     | Retry once, then prompt.         | Use the same CartMandate. Switch the payment instrument before the second attempt only if the PSP indicates the instrument is the cause. |
| Hard payment decline     | Prompt the User.                 | Do not retry the same instrument. Reuse the CartMandate when re-presenting.                                                              |

The general rule is: when in doubt, prompt the User. The protocol is designed
so that returning to the User is always a safe choice; silently widening the
authorization is not.

## Suggested Error Envelope for Samples

Sample roles in this repository emit errors through A2A messages. To keep
those samples consistent, the Python and Go samples SHOULD use the following
envelope when surfacing a failure to the Shopping Agent:

```json
{
  "result": "error",
  "error": "unresolved_constraint",
  "error_description": "Cart total 142.50 USD exceeds IntentMandate spend bound 120.00 USD.",
  "retryable": false,
  "context": {
    "intent_mandate_id": "im_01J...",
    "cart_mandate_id": "cm_01J..."
  }
}
```

- `result` and `error` mirror the
  [Receipt fields](agent_authorization.md#errors) so a Receipt and an
  in-flight error look the same to the Shopping Agent.
- `retryable` is a transport hint; it does not override the table above.
- `context` carries the identifiers needed to locate the offending Mandate
  without disclosing its contents.

This envelope is a sample-side convention, not a spec requirement. Production
deployments should align it with whatever Commerce Protocol error contract
they use.

## Related Reading

- [Flow Examples](flows.md) for the success paths these failures branch off
  from.
- [Agent Authorization Framework](agent_authorization.md) for the normative
  error codes and Receipt format.
- [Security and Privacy Considerations](security_and_privacy_considerations.md)
  for the threat model that motivates these defaults.
