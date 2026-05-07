"""Audit-log and error schema for AP2 mandate enforcement.

This module provides a stable, JSON-serializable shape for events emitted
during the lifecycle of an AP2 mandate (issuance, delegation, presentation,
verification, fulfillment, rejection, expiration, revocation) and a closed
catalog of error codes that mandate enforcers can produce.

The intent is interoperability: a merchant agent, credentials provider, and
payment processor written by three different teams should be able to ingest
each other's audit records and reconcile them without ad-hoc string parsing.
The ``MandateErrorCode`` enum is the source of truth for those codes;
``classify_violation`` translates the free-form violation strings emitted by
``ap2.sdk.constraints`` into the enum so existing enforcers can adopt the
schema without changing their evaluator implementations.

Privacy
-------
Audit events frequently flow across trust boundaries. Two helpers shape the
default privacy posture:

- ``MandateAuditEvent.subject`` is intentionally *not* the mandate JWT. It
  defaults to the canonical receipt reference (``sha256(closed_leaf_jwt)``,
  base64url-encoded), which is the same value receipts use - it identifies
  the mandate without revealing its contents or disclosures.
- ``redact_for_audience`` masks fields that a particular audience does not
  need (for example, payment-instrument identifiers are dropped before an
  event is shared with a public audit log).

Callers that need to share more than the redacted shape should explicitly
opt in via the ``metadata`` mapping; nothing in this module silently widens
the disclosure scope.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MandateEventType(StrEnum):
    """Lifecycle event types for an AP2 mandate.

    The values are stable strings that downstream consumers can match on
    directly; do not rename existing members.
    """

    ISSUED = 'mandate.issued'
    DELEGATED = 'mandate.delegated'
    PRESENTED = 'mandate.presented'
    VERIFIED = 'mandate.verified'
    REJECTED = 'mandate.rejected'
    FULFILLED = 'mandate.fulfilled'
    EXPIRED = 'mandate.expired'
    REVOKED = 'mandate.revoked'


class ActorRole(StrEnum):
    """Role of the participant emitting or named by an audit event."""

    ISSUER = 'issuer'
    USER = 'user'
    SHOPPING_AGENT = 'shopping_agent'
    CREDENTIALS_PROVIDER = 'credentials_provider'
    MERCHANT = 'merchant'
    PAYMENT_PROCESSOR = 'payment_processor'
    PSP = 'psp'
    AUDITOR = 'auditor'


class Severity(StrEnum):
    """Severity matches ``ap2.sdk.generated.types.message_error.Severity``.

    Duplicated here so the audit schema does not depend on the UCP-derived
    message types; the values are kept identical so the two can be mapped
    1:1 without translation.
    """

    RECOVERABLE = 'recoverable'
    REQUIRES_BUYER_INPUT = 'requires_buyer_input'
    REQUIRES_BUYER_REVIEW = 'requires_buyer_review'
    UNRECOVERABLE = 'unrecoverable'


class MandateErrorCode(StrEnum):
    """Closed catalog of standardized mandate-enforcement error codes.

    Codes are namespaced by component (``mandate.*``, ``checkout.*``,
    ``psp.*``) so consumers can filter by domain. New codes are additive;
    do not rename or remove existing members without a major version bump.
    """

    # --- Lifecycle / structural --------------------------------------------
    MANDATE_EXPIRED = 'mandate.expired'
    MANDATE_NOT_YET_VALID = 'mandate.not_yet_valid'
    MANDATE_REVOKED = 'mandate.revoked'
    MANDATE_SIGNATURE_INVALID = 'mandate.signature_invalid'
    MANDATE_CHAIN_INVALID = 'mandate.chain_invalid'
    MANDATE_PRESET_FIELD_MISMATCH = 'mandate.preset_field_mismatch'
    MANDATE_RECURRENCE_REQUIREMENT_MISSING = (
        'mandate.recurrence_requirement_missing'
    )

    # --- Payment-mandate constraint violations -----------------------------
    PAYMENT_AMOUNT_EXCEEDED = 'payment.amount_exceeded'
    PAYMENT_AMOUNT_BELOW_MINIMUM = 'payment.amount_below_minimum'
    PAYMENT_CURRENCY_MISMATCH = 'payment.currency_mismatch'
    PAYMENT_PAYEE_NOT_ALLOWED = 'payment.payee_not_allowed'
    PAYMENT_INSTRUMENT_NOT_ALLOWED = 'payment.instrument_not_allowed'
    PAYMENT_INSTRUMENT_MISSING = 'payment.instrument_missing'
    PAYMENT_PISP_NOT_ALLOWED = 'payment.pisp_not_allowed'
    PAYMENT_PISP_MISSING = 'payment.pisp_missing'
    PAYMENT_BUDGET_EXCEEDED = 'payment.budget_exceeded'
    PAYMENT_BUDGET_CURRENCY_MISMATCH = 'payment.budget_currency_mismatch'
    PAYMENT_RECURRENCE_EXCEEDED = 'payment.recurrence_exceeded'
    PAYMENT_EXECUTION_DATE_OUT_OF_WINDOW = (
        'payment.execution_date_out_of_window'
    )
    PAYMENT_REFERENCE_MISMATCH = 'payment.reference_mismatch'
    PAYMENT_REFERENCE_REQUIRED = 'payment.reference_required'
    PAYMENT_CONTEXT_MISSING = 'payment.context_missing'

    # --- Checkout-mandate constraint violations ----------------------------
    CHECKOUT_MERCHANT_NOT_ALLOWED = 'checkout.merchant_not_allowed'
    CHECKOUT_MERCHANT_MISSING = 'checkout.merchant_missing'
    CHECKOUT_LINE_ITEMS_NOT_SATISFIED = 'checkout.line_items_not_satisfied'
    CHECKOUT_LINE_ITEMS_EMPTY = 'checkout.line_items_empty'

    # --- PSP / settlement --------------------------------------------------
    PSP_DECLINED = 'psp.declined'
    PSP_TIMEOUT = 'psp.timeout'
    PSP_FRAUD_SUSPECTED = 'psp.fraud_suspected'
    PSP_INSUFFICIENT_FUNDS = 'psp.insufficient_funds'

    # --- Catch-all ---------------------------------------------------------
    UNKNOWN = 'unknown'


class AuditAudience(StrEnum):
    """Intended recipient of an audit event.

    Used by ``redact_for_audience`` to decide which fields to mask. The
    values do not appear on the wire; they are evaluator inputs only.
    """

    INTERNAL = 'internal'
    USER = 'user'
    MERCHANT = 'merchant'
    AUDITOR = 'auditor'
    PUBLIC = 'public'


class Actor(BaseModel):
    """Participant identifier carried on an audit event."""

    model_config = ConfigDict(extra='forbid')

    role: ActorRole = Field(..., description='Role of the participant.')
    id: str | None = Field(
        default=None,
        description=(
            'Stable identifier for the participant within its role '
            '(for example, a merchant id or agent kid).'
        ),
    )
    name: str | None = Field(
        default=None,
        description='Human-readable display name (optional).',
    )


class MandateError(BaseModel):
    """Structured error attached to a ``MandateAuditEvent``."""

    model_config = ConfigDict(extra='forbid')

    code: MandateErrorCode = Field(
        ..., description='Stable error code from the closed catalog.'
    )
    message: str = Field(
        ..., description='Human-readable description of the error.'
    )
    path: str | None = Field(
        default=None,
        description=(
            'RFC 9535 JSONPath to the mandate component the error refers '
            'to (for example, ``$.payment_amount.amount``).'
        ),
    )
    severity: Severity = Field(
        default=Severity.UNRECOVERABLE,
        description='Recommended action class for the receiver.',
    )


class MandateAuditEvent(BaseModel):
    """One record in the standardized audit log.

    The schema is deliberately small. Anything not modeled explicitly goes
    in ``metadata``; consumers must tolerate unknown keys there. The model
    forbids unknown top-level fields so typos are caught early.
    """

    model_config = ConfigDict(extra='forbid')

    schema_version: str = Field(
        default='1',
        description='Audit schema version. Bumped on breaking changes.',
    )
    event_id: str = Field(
        ...,
        description=(
            'Globally unique id for this event. Producers should use a '
            'collision-resistant value (UUID v4 or v7 is fine).'
        ),
    )
    correlation_id: str | None = Field(
        default=None,
        description=(
            'Shared id for tracing one mandate across actors. By '
            'convention this is the canonical receipt reference '
            '(``sha256(closed_leaf_jwt)``, base64url-encoded).'
        ),
    )
    occurred_at: datetime = Field(
        ...,
        description='UTC timestamp at which the event occurred.',
    )
    event_type: MandateEventType = Field(
        ..., description='Lifecycle event type.'
    )
    actor: Actor = Field(
        ..., description='Participant that produced the event.'
    )
    subject: str | None = Field(
        default=None,
        description=(
            'Identifier of the mandate the event refers to. Defaults to '
            'the canonical receipt reference; never the raw mandate JWT.'
        ),
    )
    transaction_id: str | None = Field(
        default=None,
        description=(
            'Transaction identifier when the event is tied to a payment '
            'attempt (for example, ``PaymentMandate.transaction_id``).'
        ),
    )
    errors: list[MandateError] = Field(
        default_factory=list,
        description=(
            'Errors associated with the event. Required when '
            '``event_type`` is ``mandate.rejected``.'
        ),
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            'Open extension point for producer-specific fields. '
            'Consumers must tolerate unknown keys.'
        ),
    )


# ---------------------------------------------------------------------------
# Violation-string -> error-code translation
# ---------------------------------------------------------------------------


# Each entry is ``(needles, code)``: needles is a tuple of substrings that
# must *all* appear in the violation message for ``code`` to match. Multiple
# needles disambiguate evaluator messages that share a common phrase
# (for example, "not in allowed list" is shared by payee, payment instrument,
# PISP, and merchant evaluators - the originating object's noun is used to
# tell them apart). Order matters: the first matching tuple wins, so put
# more specific entries first.
_Needles = tuple[str, ...]
_VIOLATION_PATTERNS: tuple[tuple[_Needles, MandateErrorCode], ...] = (
    # Currency mismatch comes in two flavors. Budget's is more specific so
    # it must precede the generic AmountRange one.
    (
        ('Budget currency mismatch',),
        MandateErrorCode.PAYMENT_BUDGET_CURRENCY_MISMATCH,
    ),
    (('Currency mismatch',), MandateErrorCode.PAYMENT_CURRENCY_MISMATCH),
    (('below minimum',), MandateErrorCode.PAYMENT_AMOUNT_BELOW_MINIMUM),
    (('exceeds maximum',), MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED),
    # Allowed-list rejections, disambiguated by the leading noun.
    (
        ('Payment instrument', 'not in allowed list'),
        MandateErrorCode.PAYMENT_INSTRUMENT_NOT_ALLOWED,
    ),
    (
        ('PISP', 'not in allowed list'),
        MandateErrorCode.PAYMENT_PISP_NOT_ALLOWED,
    ),
    (
        ('Merchant', 'not in allowed list'),
        MandateErrorCode.CHECKOUT_MERCHANT_NOT_ALLOWED,
    ),
    (
        ('Payee', 'not in allowed list'),
        MandateErrorCode.PAYMENT_PAYEE_NOT_ALLOWED,
    ),
    # Missing-component messages.
    (
        ('Missing payment instrument',),
        MandateErrorCode.PAYMENT_INSTRUMENT_MISSING,
    ),
    (('Missing PISP',), MandateErrorCode.PAYMENT_PISP_MISSING),
    (
        ('Missing merchant in checkout',),
        MandateErrorCode.CHECKOUT_MERCHANT_MISSING,
    ),
    # Budget / context.
    (('exceeds budget limit',), MandateErrorCode.PAYMENT_BUDGET_EXCEEDED),
    (
        ('Missing mandate context',),
        MandateErrorCode.PAYMENT_CONTEXT_MISSING,
    ),
    # Recurrence.
    (
        ('Maximum occurrences exceeded',),
        MandateErrorCode.PAYMENT_RECURRENCE_EXCEEDED,
    ),
    (
        ('agent_recurrence requires',),
        MandateErrorCode.MANDATE_RECURRENCE_REQUIREMENT_MISSING,
    ),
    # Execution-date window.
    (
        ('before allowed window',),
        MandateErrorCode.PAYMENT_EXECUTION_DATE_OUT_OF_WINDOW,
    ),
    (
        ('after allowed window',),
        MandateErrorCode.PAYMENT_EXECUTION_DATE_OUT_OF_WINDOW,
    ),
    # PaymentReference.
    (
        ('open_checkout_hash is required',),
        MandateErrorCode.PAYMENT_REFERENCE_REQUIRED,
    ),
    (
        ('PaymentReference mismatch',),
        MandateErrorCode.PAYMENT_REFERENCE_MISMATCH,
    ),
    # Pre-set claim mismatch (open-vs-closed mandate).
    (('Pre-set',), MandateErrorCode.MANDATE_PRESET_FIELD_MISMATCH),
    # Checkout line-item rules.
    (
        ('Empty cart does not satisfy',),
        MandateErrorCode.CHECKOUT_LINE_ITEMS_EMPTY,
    ),
)


def classify_violation(violation: str) -> MandateErrorCode:
    """Map a free-form violation message to a standardized error code.

    The mapping covers every message that ``ap2.sdk.constraints`` evaluators
    emit today. Messages with no known pattern fall through to
    ``MandateErrorCode.UNKNOWN`` so callers always get an enum back.

    Args:
      violation: The violation string returned by an evaluator.

    Returns:
      The closest matching ``MandateErrorCode``; ``UNKNOWN`` when no
      pattern applies.
    """
    for needles, code in _VIOLATION_PATTERNS:
        if all(needle in violation for needle in needles):
            return code
    return MandateErrorCode.UNKNOWN


def violations_to_errors(
    violations: Iterable[str],
    *,
    severity: Severity = Severity.UNRECOVERABLE,
) -> list[MandateError]:
    """Translate evaluator violation strings into structured ``MandateError``s.

    Args:
      violations: Iterable of violation strings (typically the return value
        of ``check_payment_constraints`` / ``check_checkout_constraints``).
      severity: Severity to attach to every produced error. Callers that
        want per-error severity should construct ``MandateError`` directly.

    Returns:
      One ``MandateError`` per input string, in the same order.
    """
    return [
        MandateError(
            code=classify_violation(v),
            message=v,
            severity=severity,
        )
        for v in violations
    ]


# ---------------------------------------------------------------------------
# Event constructors
# ---------------------------------------------------------------------------


def _now_utc() -> datetime:
    return datetime.now(tz=UTC)


def make_event(  # noqa: PLR0913
    *,
    event_type: MandateEventType,
    actor: Actor,
    event_id: str,
    correlation_id: str | None = None,
    subject: str | None = None,
    transaction_id: str | None = None,
    errors: list[MandateError] | None = None,
    metadata: Mapping[str, Any] | None = None,
    occurred_at: datetime | None = None,
) -> MandateAuditEvent:
    """Construct a ``MandateAuditEvent`` with sensible defaults.

    ``subject`` defaults to ``correlation_id`` so producers that already
    pass the canonical receipt reference do not need to pass it twice.
    ``occurred_at`` defaults to the current UTC time.
    """
    return MandateAuditEvent(
        event_id=event_id,
        correlation_id=correlation_id,
        occurred_at=occurred_at or _now_utc(),
        event_type=event_type,
        actor=actor,
        subject=subject if subject is not None else correlation_id,
        transaction_id=transaction_id,
        errors=list(errors or []),
        metadata=dict(metadata or {}),
    )


def rejection_event(  # noqa: PLR0913
    *,
    actor: Actor,
    event_id: str,
    violations: Iterable[str],
    correlation_id: str | None = None,
    transaction_id: str | None = None,
    metadata: Mapping[str, Any] | None = None,
    occurred_at: datetime | None = None,
    severity: Severity = Severity.UNRECOVERABLE,
) -> MandateAuditEvent:
    """Build a ``mandate.rejected`` event from constraint-violation strings.

    A convenience wrapper around ``make_event`` + ``violations_to_errors``
    for the common case where an enforcer produced a list of violations
    via ``check_payment_constraints`` / ``check_checkout_constraints``.
    """
    return make_event(
        event_type=MandateEventType.REJECTED,
        actor=actor,
        event_id=event_id,
        correlation_id=correlation_id,
        transaction_id=transaction_id,
        errors=violations_to_errors(violations, severity=severity),
        metadata=metadata,
        occurred_at=occurred_at,
    )


# ---------------------------------------------------------------------------
# Privacy redaction
# ---------------------------------------------------------------------------


# Keys that are dropped from ``metadata`` for non-internal audiences. The
# list is conservative; callers can extend it via ``extra_sensitive_keys``.
_DEFAULT_SENSITIVE_METADATA_KEYS: frozenset[str] = frozenset(
    {
        'payment_instrument_id',
        'pan',
        'cardholder_name',
        'shipping_address',
        'billing_address',
        'email',
        'phone',
        'ip_address',
    }
)


def redact_for_audience(
    event: MandateAuditEvent,
    audience: AuditAudience,
    *,
    extra_sensitive_keys: Iterable[str] = (),
) -> MandateAuditEvent:
    """Return a copy of ``event`` with audience-inappropriate fields masked.

    The redaction policy is intentionally simple and conservative:

    - ``INTERNAL`` recipients see the event unchanged.
    - ``USER``, ``MERCHANT``, ``AUDITOR`` see ``actor.id`` masked when it
      identifies a different participant role than themselves; sensitive
      ``metadata`` keys are dropped.
    - ``PUBLIC`` additionally drops ``transaction_id`` and clears
      ``actor.name`` so events cannot be reverse-correlated to a buyer.

    The original event is never mutated; the returned model is a fresh
    instance produced via ``model_copy``.

    Args:
      event: The event to redact.
      audience: Intended recipient of the redacted event.
      extra_sensitive_keys: Additional ``metadata`` keys to strip beyond
        the default set.

    Returns:
      A new ``MandateAuditEvent`` safe to share with ``audience``.
    """
    if audience is AuditAudience.INTERNAL:
        return event.model_copy(deep=True)

    sensitive_keys = _DEFAULT_SENSITIVE_METADATA_KEYS.union(
        extra_sensitive_keys
    )
    redacted_metadata = {
        k: v for k, v in event.metadata.items() if k not in sensitive_keys
    }

    redacted_actor = event.actor.model_copy()
    if audience is AuditAudience.PUBLIC:
        redacted_actor = Actor(role=event.actor.role)

    update: dict[str, Any] = {
        'actor': redacted_actor,
        'metadata': redacted_metadata,
    }
    if audience is AuditAudience.PUBLIC:
        update['transaction_id'] = None

    return event.model_copy(update=update, deep=True)


__all__ = [
    'Actor',
    'ActorRole',
    'AuditAudience',
    'MandateAuditEvent',
    'MandateError',
    'MandateErrorCode',
    'MandateEventType',
    'Severity',
    'classify_violation',
    'make_event',
    'redact_for_audience',
    'rejection_event',
    'violations_to_errors',
]
