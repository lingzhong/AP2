# Failure Handling and Mandate Constraint Enforcement

The published AP2 sample agents in
[`code/samples/python/`](https://github.com/google-agentic-commerce/AP2/tree/main/code/samples/python)
walk the happy path: an intent is captured, a cart is signed by a merchant, a
payment is authorized, and a receipt comes back. Production deployments do not
get to assume that. Stock changes between intent and checkout, prices drift,
PSPs decline, and mandates expire mid-flow. This page describes recommended
patterns for handling those failures while remaining within the constraints the
User authorized.

It is non-normative implementation guidance. The error codes referenced here
(`unresolved_constraint`, `invalid_mandate`, etc.) are the ones defined in the
[Agent Authorization](agent_authorization.md#errors) framework.

## Principles

Three principles drive every recovery decision in the patterns below:

  - **Stay inside the mandate.** Any retry or substitution that would require a
    constraint outside the signed `IntentMandate` or `CartMandate` is not a
    retry — it is a new authorization. The Shopping Agent MUST obtain fresh
    consent before continuing.
  - **Prefer terminating to guessing.** If the agent cannot prove an action is
    still authorized, it should abort and surface the failure rather than
    infer permission from context. Mandates exist precisely so that
    interpretation by an LLM is not the source of authority.
  - **Make the failure auditable.** Every recovery branch — retry, prompt,
    revoke, abandon — should leave a record that pairs the failure cause with
    the Mandate it applied to. This is what makes after-the-fact accountability
    possible.

## Recovery decision matrix

The decision an agent must make on any failure is one of: **retry**,
**re-prompt the User**, **request a new Mandate**, or **abort**. The right
choice is determined by which signed Mandate is still trustworthy after the
failure.

  - **Transient network or 5xx from Merchant or PSP** — *Retry with backoff.*
    The signed Mandate is still valid; only the transport failed.
  - **Cart amended (out of stock, substitution, price drift within limits)** —
    *Re-prompt the User.* The cart the User saw is no longer the cart that
    would be charged. A new `CartMandate` MUST be obtained.
  - **Price exceeds `IntentMandate` limits** — *Abort or capture a new
    `IntentMandate`.* The original intent does not authorize the new amount;
    continuing would violate the constraint.
  - **Merchant outside `IntentMandate.merchants`** — *Abort.* The `merchants`
    field is an explicit allowlist; falling back to another merchant requires
    a new intent.
  - **SKU outside `IntentMandate.skus`** — *Abort or capture a new intent.*
    Same reasoning as `merchants`.
  - **Payment declined by Credential Provider or PSP** — *Re-prompt the
    User.* The User must pick a different instrument; the agent cannot
    silently choose one that was not previously offered.
  - **Mandate expired mid-flow (`intent_expiry`, `cart_expiry`)** — *Restart
    from the expired step.* Expiry is a hard deadline. Resume by re-issuing
    the expired Mandate, not by ignoring the timestamp.
  - **`unresolved_constraint` from the Verifier** — *Fall back to the closed
    Mandate path.* Defined in
    [Agent Authorization](agent_authorization.md#errors): the Verifier could
    not evaluate the constraint, so a User-approved closed Mandate is
    required.
  - **`invalid_credential` or `invalid_mandate`** — *Abort.* Terminal errors
    in the Authorization Framework; no safe retry path exists.

## Scenario: Cart amended after intent

The Shopping Agent assembles a cart, presents it to the User, and obtains an
`IntentMandate`. Between intent capture and `CartMandate` signing, the merchant
reports that one of the items is out of stock and offers a substitute.

  - **What is still valid:** the `IntentMandate`, provided the substitute is
    consistent with `natural_language_description`, `merchants` (if set), and
    `skus` (if set).
  - **What is no longer valid:** any prior unsigned cart preview the User saw.
  - **Recommended pattern:**
        1. The Merchant MUST NOT silently substitute. It returns the amended
           cart contents to the Shopping Agent.
        2. The Shopping Agent MUST surface the change to the User and obtain
           a fresh `CartMandate` over the new `CartContents`. The existing
           `IntentMandate` continues to apply, so the User is approving the
           new cart against the same intent.
        3. If the substitute violates the intent (different category, outside
           `skus`), the agent MUST abort and offer to capture a new intent
           instead of pushing past the constraint.

!!! warning "Why not auto-accept"

    The `user_cart_confirmation_required` field on `CartContents` is the
    explicit knob for this case. If the merchant set it to `true`, the User
    confirms the amended cart. If the agent ever needs to make a substitution
    decision on its own, the original intent must already authorize that
    substitution — silent fallbacks are a constraint bypass.

## Scenario: Price drift beyond intent limits

`IntentMandate` does not currently carry a price ceiling field, but
deployments commonly enforce one through constraints on the closed
`PaymentMandate` evaluated against the open one. The
[`AmountRangeEvaluator`](https://github.com/google-agentic-commerce/AP2/blob/main/code/sdk/python/ap2/sdk/constraints.py)
returns violation messages such as
`Amount {value} exceeds maximum {limit}` when an out-of-range payment is
proposed.

  - **What the evaluator returns:** a list of human-readable violations, or
    `[]` if the constraint is satisfied. An empty list is the only signal
    that the action is authorized; any non-empty list MUST stop the flow.
  - **Recommended pattern:**
        1. Run all registered evaluators *before* presenting the cart to the
           User. Treat each violation as a separate failure event for
           auditing.
        2. If violations exist, the agent MUST NOT show the cart as
           "ready" — it presents the violations and asks the User whether to
           cancel, narrow the cart, or capture a new intent at a higher limit.
        3. Never silently re-issue an `IntentMandate` with a higher limit on
           behalf of the User. A new limit is a new intent, and it requires
           informed consent.

```python
# Sketch only — evaluator wiring lives in ap2/sdk/constraints.py.
violations = evaluator.evaluate(closed_payment_mandate, open_checkout_hash)
if violations:
    audit.record("constraint_violation", mandate_id=mandate.id, reasons=violations)
    return RecoveryAction.PROMPT_USER  # or ABORT, never AUTO_RETRY
```

## Scenario: Payment declined by PSP

The Credential Provider or PSP returns a decline after the User has signed the
Payment Mandate. The signed mandate is still cryptographically valid; what
failed is the downstream authorization at the network or issuer.

  - **What is still valid:** the `CartMandate` (subject to `cart_expiry`) and
    the User's intent.
  - **What is no longer valid:** the chosen payment instrument, for this
    attempt.
  - **Recommended pattern:**
        1. Treat the decline as a structural prompt for the User: present the
           PSP-provided reason (without leaking PCI/PII) and let the User
           select another instrument from the Credential Provider.
        2. The new selection produces a new `PaymentMandateContents` and a
           new signature. The old `PaymentMandate` MUST NOT be replayed
           against a different instrument.
        3. If `cart_expiry` has not passed, the existing `CartMandate` can
           be reused with the new `PaymentMandate`. If it has, restart from
           the cart step.

!!! note "Bounding retries"

    Repeated declines against different instruments can become a signal of
    fraud or testing. Agents SHOULD cap the number of payment attempts per
    cart and audit each attempt, so an issuer can correlate retries during
    later dispute review.

## Scenario: Mandate expiry mid-flow

`IntentMandate.intent_expiry` and `CartContents.cart_expiry` are both ISO 8601
deadlines. They can fire between any two steps of a flow.

  - **Before any verification:** the agent SHOULD compare the expiry to the
    current time, with a small safety margin (commonly seconds, not minutes),
    and treat near-expiry mandates as expired.
  - **Recommended pattern:**
        1. If `intent_expiry` has passed, the agent MUST restart from intent
           capture. Cart and payment artifacts generated under the expired
           intent are not safe to carry forward.
        2. If `cart_expiry` has passed but `intent_expiry` has not, the agent
           SHOULD re-fetch a fresh cart from the same merchant under the same
           intent. The User does not need to re-state intent, only re-confirm
           the new cart.
        3. The merchant's short-lived JWT (`exp` claim on
           `merchant_authorization`, "5-15 minutes" per the
           [Checkout Mandate](checkout_mandate.md) description) is the
           operational floor; the agent SHOULD respect whichever expiry comes
           first.

## Constraint validation pattern

Across all four scenarios the same defensive shape applies:

  1. **Compute the candidate action** (a cart, a payment, a substitution).
  2. **Run every applicable evaluator** against the candidate, collecting
     violations.
  3. **Branch on the collected violations**, not on the LLM's confidence.
  4. **Record the decision and the inputs** before continuing.

This keeps the agent's autonomy bounded by the Mandate the User signed, which
is the property the protocol is designed to give Merchants, PSPs, and Issuers.
A retry that the agent cannot justify against a Mandate is indistinguishable,
from the network's perspective, from an unauthorized transaction.

## Related

  - [Agent Authorization Framework — Errors](agent_authorization.md#errors)
  - [Flows](flows.md)
  - [Security and Privacy Considerations](security_and_privacy_considerations.md)
  - [Implementation Considerations](implementation_considerations.md)
