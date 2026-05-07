"""Tests for the audit-log + error schema (``ap2.sdk.audit``)."""

from datetime import UTC, datetime

import pytest

from ap2.sdk.audit import (
    Actor,
    ActorRole,
    AuditAudience,
    MandateAuditEvent,
    MandateError,
    MandateErrorCode,
    MandateEventType,
    Severity,
    classify_violation,
    make_event,
    redact_for_audience,
    rejection_event,
    violations_to_errors,
)
from ap2.sdk.constraints import (
    MandateContext,
    check_payment_constraints,
    merchant_matches,
)
from ap2.sdk.generated.open_payment_mandate import (
    AllowedPayees,
    AllowedPaymentInstruments,
    AmountRange,
    Budget,
    OpenPaymentMandate,
)
from ap2.sdk.generated.payment_mandate import PaymentMandate
from ap2.sdk.generated.types.amount import Amount
from ap2.sdk.generated.types.jwk import JsonWebKey
from ap2.sdk.generated.types.merchant import Merchant
from ap2.sdk.generated.types.payment_instrument import PaymentInstrument
from ap2.sdk.utils import ec_key_to_jwk
from cryptography.hazmat.primitives.asymmetric import ec
from pydantic import ValidationError


_DUMMY_KEY = ec.generate_private_key(ec.SECP256R1())
_CNF: JsonWebKey = {
    'jwk': ec_key_to_jwk(_DUMMY_KEY.public_key()).model_dump(exclude_none=True)
}


# ── Enum exhaustiveness ────────────────────────────────────────────────────


def test_event_type_values_are_namespaced():
    """Every event type uses the ``mandate.*`` namespace."""
    for member in MandateEventType:
        assert member.value.startswith('mandate.')


def test_error_code_values_are_namespaced():
    """Every error code is namespaced by component."""
    allowed_prefixes = ('mandate.', 'payment.', 'checkout.', 'psp.', 'unknown')
    for member in MandateErrorCode:
        assert member.value.startswith(allowed_prefixes), member


def test_severity_matches_message_error_severity():
    """``audit.Severity`` mirrors UCP ``MessageError.Severity`` 1:1."""
    from ap2.sdk.generated.types.message_error import (
        Severity as UcpSeverity,
    )

    assert {s.value for s in Severity} == {s.value for s in UcpSeverity}


# ── Actor & MandateError validation ────────────────────────────────────────


def test_actor_requires_role():
    with pytest.raises(ValidationError):
        Actor()  # type: ignore[call-arg]


def test_actor_forbids_unknown_fields():
    with pytest.raises(ValidationError):
        Actor(role=ActorRole.MERCHANT, foo='bar')  # type: ignore[call-arg]


def test_mandate_error_default_severity_is_unrecoverable():
    err = MandateError(
        code=MandateErrorCode.PSP_DECLINED, message='Declined by issuer'
    )
    assert err.severity is Severity.UNRECOVERABLE


def test_mandate_error_round_trips_via_json():
    original = MandateError(
        code=MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED,
        message='Amount 6000 exceeds maximum 5000',
        path='$.payment_amount.amount',
        severity=Severity.REQUIRES_BUYER_REVIEW,
    )
    decoded = MandateError.model_validate_json(original.model_dump_json())
    assert decoded == original


# ── MandateAuditEvent shape ────────────────────────────────────────────────


def test_audit_event_minimum_required_fields():
    event = MandateAuditEvent(
        event_id='evt-1',
        occurred_at=datetime(2026, 5, 7, 12, 0, tzinfo=UTC),
        event_type=MandateEventType.VERIFIED,
        actor=Actor(role=ActorRole.MERCHANT, id='m-1'),
    )
    assert event.errors == []
    assert event.metadata == {}
    assert event.schema_version == '1'


def test_audit_event_forbids_unknown_top_level_fields():
    with pytest.raises(ValidationError):
        MandateAuditEvent(
            event_id='evt-1',
            occurred_at=datetime(2026, 5, 7, tzinfo=UTC),
            event_type=MandateEventType.ISSUED,
            actor=Actor(role=ActorRole.ISSUER),
            unknown='oops',  # type: ignore[call-arg]
        )


def test_audit_event_round_trips_via_json():
    original = MandateAuditEvent(
        event_id='evt-1',
        correlation_id='ref-abc',
        occurred_at=datetime(2026, 5, 7, 12, 0, tzinfo=UTC),
        event_type=MandateEventType.REJECTED,
        actor=Actor(role=ActorRole.MERCHANT, id='m-1', name='Cat Store'),
        subject='ref-abc',
        transaction_id='tx-99',
        errors=[
            MandateError(
                code=MandateErrorCode.PAYMENT_BUDGET_EXCEEDED,
                message='budget exceeded',
            )
        ],
        metadata={'attempt': 2},
    )
    decoded = MandateAuditEvent.model_validate_json(original.model_dump_json())
    assert decoded == original


# ── classify_violation ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    'violation, expected_code',
    [
        (
            'Currency mismatch: expected USD, got EUR',
            MandateErrorCode.PAYMENT_CURRENCY_MISMATCH,
        ),
        (
            'Amount 100 below minimum 500',
            MandateErrorCode.PAYMENT_AMOUNT_BELOW_MINIMUM,
        ),
        (
            'Amount 6000 exceeds maximum 5000',
            MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED,
        ),
        (
            'Payee Acme not in allowed list',
            MandateErrorCode.PAYMENT_PAYEE_NOT_ALLOWED,
        ),
        (
            'Payment instrument pi-2 not in allowed list',
            MandateErrorCode.PAYMENT_INSTRUMENT_NOT_ALLOWED,
        ),
        (
            'Missing payment instrument in closed mandate',
            MandateErrorCode.PAYMENT_INSTRUMENT_MISSING,
        ),
        (
            'PISP foo not in allowed list',
            MandateErrorCode.PAYMENT_PISP_NOT_ALLOWED,
        ),
        (
            'Missing PISP in closed mandate',
            MandateErrorCode.PAYMENT_PISP_MISSING,
        ),
        (
            'Budget currency mismatch: expected USD, got EUR',
            MandateErrorCode.PAYMENT_BUDGET_CURRENCY_MISMATCH,
        ),
        (
            'Cumulative spend 800 exceeds budget limit 500 (past spend: 300)',
            MandateErrorCode.PAYMENT_BUDGET_EXCEEDED,
        ),
        (
            'Missing mandate context required to evaluate budget',
            MandateErrorCode.PAYMENT_CONTEXT_MISSING,
        ),
        (
            'Missing mandate context required to evaluate recurrence',
            MandateErrorCode.PAYMENT_CONTEXT_MISSING,
        ),
        (
            'Maximum occurrences exceeded: 5 >= 5',
            MandateErrorCode.PAYMENT_RECURRENCE_EXCEEDED,
        ),
        (
            'Execution date 2026-05-07 is before allowed window 2026-06-01',
            MandateErrorCode.PAYMENT_EXECUTION_DATE_OUT_OF_WINDOW,
        ),
        (
            'Execution date 2026-05-07 is after allowed window 2026-04-01',
            MandateErrorCode.PAYMENT_EXECUTION_DATE_OUT_OF_WINDOW,
        ),
        (
            'open_checkout_hash is required to evaluate PaymentReference '
            'constraints',
            MandateErrorCode.PAYMENT_REFERENCE_REQUIRED,
        ),
        (
            'PaymentReference mismatch: expected open checkout hash X, got Y',
            MandateErrorCode.PAYMENT_REFERENCE_MISMATCH,
        ),
        (
            'Pre-set payee mismatch: expected Acme, got Bogus',
            MandateErrorCode.MANDATE_PRESET_FIELD_MISMATCH,
        ),
        (
            'payment.agent_recurrence requires payment.amount_range constraint',
            MandateErrorCode.MANDATE_RECURRENCE_REQUIREMENT_MISSING,
        ),
        (
            'Empty cart does not satisfy line_items constraint',
            MandateErrorCode.CHECKOUT_LINE_ITEMS_EMPTY,
        ),
        (
            'Missing merchant in checkout',
            MandateErrorCode.CHECKOUT_MERCHANT_MISSING,
        ),
        (
            'Merchant Bogus not in allowed list',
            MandateErrorCode.CHECKOUT_MERCHANT_NOT_ALLOWED,
        ),
    ],
)
def test_classify_violation_known_messages(violation, expected_code):
    assert classify_violation(violation) is expected_code


def test_classify_violation_unknown_falls_back_to_unknown():
    assert classify_violation('something we have never seen') is (
        MandateErrorCode.UNKNOWN
    )


# ── violations_to_errors ───────────────────────────────────────────────────


def test_violations_to_errors_preserves_order_and_messages():
    violations = [
        'Currency mismatch: expected USD, got EUR',
        'Amount 6000 exceeds maximum 5000',
    ]
    errors = violations_to_errors(violations)
    assert [e.message for e in errors] == violations
    assert [e.code for e in errors] == [
        MandateErrorCode.PAYMENT_CURRENCY_MISMATCH,
        MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED,
    ]


def test_violations_to_errors_applies_severity():
    errors = violations_to_errors(
        ['Amount 6000 exceeds maximum 5000'],
        severity=Severity.REQUIRES_BUYER_REVIEW,
    )
    assert errors[0].severity is Severity.REQUIRES_BUYER_REVIEW


# ── make_event / rejection_event ──────────────────────────────────────────


def test_make_event_defaults_subject_to_correlation_id():
    event = make_event(
        event_type=MandateEventType.VERIFIED,
        actor=Actor(role=ActorRole.MERCHANT),
        event_id='evt-1',
        correlation_id='ref-abc',
    )
    assert event.subject == 'ref-abc'


def test_make_event_explicit_subject_overrides_correlation_id():
    event = make_event(
        event_type=MandateEventType.VERIFIED,
        actor=Actor(role=ActorRole.MERCHANT),
        event_id='evt-1',
        correlation_id='ref-abc',
        subject='other-ref',
    )
    assert event.subject == 'other-ref'


def test_make_event_uses_now_when_occurred_at_missing():
    before = datetime.now(tz=UTC)
    event = make_event(
        event_type=MandateEventType.VERIFIED,
        actor=Actor(role=ActorRole.MERCHANT),
        event_id='evt-1',
    )
    after = datetime.now(tz=UTC)
    assert before <= event.occurred_at <= after


def test_rejection_event_attaches_classified_errors():
    event = rejection_event(
        actor=Actor(role=ActorRole.MERCHANT, id='m-1'),
        event_id='evt-1',
        violations=[
            'Amount 6000 exceeds maximum 5000',
            'Payee Acme not in allowed list',
        ],
        correlation_id='ref-abc',
        transaction_id='tx-1',
    )
    assert event.event_type is MandateEventType.REJECTED
    assert [e.code for e in event.errors] == [
        MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED,
        MandateErrorCode.PAYMENT_PAYEE_NOT_ALLOWED,
    ]
    assert event.transaction_id == 'tx-1'
    assert event.subject == 'ref-abc'


# ── End-to-end: constraint violations to audit event ──────────────────────


def _open_payment(**kw):
    defaults = dict(constraints=[], cnf=_CNF)
    defaults.update(kw)
    return OpenPaymentMandate(**defaults)


def _closed_payment(**kw):
    defaults = dict(
        transaction_id='tx_1',
        payee=Merchant(name='Shop', id='s-1'),
        payment_amount=Amount(amount=1000, currency='USD'),
        payment_instrument=PaymentInstrument(id='pi-1', type='credit'),
    )
    defaults.update(kw)
    return PaymentMandate(**defaults)


def test_constraint_violations_round_trip_into_rejection_event():
    """Real evaluator output flows into a structured audit event."""
    open_mandate = _open_payment(
        constraints=[
            AmountRange(currency='USD', min=0, max=500),
            AllowedPayees(allowed=[Merchant(id='other', name='Other')]),
            AllowedPaymentInstruments(
                allowed=[PaymentInstrument(id='pi-allowed', type='credit')]
            ),
            Budget(currency='USD', max=1.0),
        ]
    )
    closed = _closed_payment(
        payment_amount=Amount(amount=2000, currency='USD'),
    )
    context = MandateContext(total_amount=0)
    violations = check_payment_constraints(
        open_mandate, closed, mandate_context=context
    )
    assert violations  # sanity: evaluator produced violations

    event = rejection_event(
        actor=Actor(role=ActorRole.MERCHANT, id='m-1'),
        event_id='evt-1',
        violations=violations,
        correlation_id='ref-abc',
    )
    codes = {e.code for e in event.errors}
    # We expect at least amount-exceeded, payee-not-allowed,
    # payment-instrument-not-allowed and a budget-related error.
    assert MandateErrorCode.PAYMENT_AMOUNT_EXCEEDED in codes
    assert MandateErrorCode.PAYMENT_PAYEE_NOT_ALLOWED in codes
    assert MandateErrorCode.PAYMENT_INSTRUMENT_NOT_ALLOWED in codes
    assert MandateErrorCode.PAYMENT_BUDGET_EXCEEDED in codes
    # No violation should fall through as UNKNOWN.
    assert MandateErrorCode.UNKNOWN not in codes


# ── redact_for_audience ────────────────────────────────────────────────────


def _full_event() -> MandateAuditEvent:
    return MandateAuditEvent(
        event_id='evt-1',
        correlation_id='ref-abc',
        occurred_at=datetime(2026, 5, 7, tzinfo=UTC),
        event_type=MandateEventType.REJECTED,
        actor=Actor(role=ActorRole.MERCHANT, id='m-1', name='Cat Store'),
        subject='ref-abc',
        transaction_id='tx-99',
        errors=[
            MandateError(
                code=MandateErrorCode.PAYMENT_INSTRUMENT_NOT_ALLOWED,
                message='Payment instrument pi-2 not in allowed list',
            )
        ],
        metadata={
            'payment_instrument_id': 'pi-2',
            'reason': 'card declined',
            'shipping_address': '1 Infinite Loop',
        },
    )


def test_redact_internal_returns_unchanged_copy():
    event = _full_event()
    redacted = redact_for_audience(event, AuditAudience.INTERNAL)
    assert redacted == event
    assert redacted is not event  # defensive copy


def test_redact_for_user_strips_sensitive_metadata():
    event = _full_event()
    redacted = redact_for_audience(event, AuditAudience.USER)
    assert 'payment_instrument_id' not in redacted.metadata
    assert 'shipping_address' not in redacted.metadata
    assert redacted.metadata == {'reason': 'card declined'}
    # User audience keeps the actor identity so the user knows who acted.
    assert redacted.actor.id == 'm-1'
    assert redacted.actor.name == 'Cat Store'
    # Errors and core identifiers survive.
    assert redacted.errors == event.errors
    assert redacted.transaction_id == event.transaction_id


def test_redact_for_public_drops_actor_identity_and_transaction_id():
    event = _full_event()
    redacted = redact_for_audience(event, AuditAudience.PUBLIC)
    assert redacted.actor.id is None
    assert redacted.actor.name is None
    assert redacted.actor.role is ActorRole.MERCHANT
    assert redacted.transaction_id is None
    # Subject (a hash, not raw data) is preserved as the only correlation key.
    assert redacted.subject == 'ref-abc'


def test_redact_does_not_mutate_input():
    event = _full_event()
    snapshot = event.model_dump()
    redact_for_audience(event, AuditAudience.PUBLIC)
    assert event.model_dump() == snapshot


def test_redact_extra_sensitive_keys():
    event = _full_event()
    redacted = redact_for_audience(
        event, AuditAudience.USER, extra_sensitive_keys=['reason']
    )
    assert redacted.metadata == {}


# ── classify_violation: real-world evaluator messages ─────────────────────


def test_no_evaluator_message_falls_back_to_unknown():
    """Sanity: every literal violation string used by today's evaluators
    must classify to a known code, not UNKNOWN.

    If you add a new evaluator with a new violation prefix, also extend
    ``_VIOLATION_PATTERNS`` in ``audit.py`` so its messages classify.
    """
    representative_messages = [
        'Currency mismatch: expected USD, got EUR',
        'Amount 1 below minimum 5',
        'Amount 9 exceeds maximum 5',
        'Payee Acme not in allowed list',
        'Payment instrument pi-2 not in allowed list',
        'Missing payment instrument in closed mandate',
        'PISP foo not in allowed list',
        'Missing PISP in closed mandate',
        'Budget currency mismatch: expected USD, got EUR',
        'Cumulative spend 8 exceeds budget limit 5 (past spend: 0)',
        'Missing mandate context required to evaluate budget',
        'Missing mandate context required to evaluate recurrence',
        'Maximum occurrences exceeded: 5 >= 5',
        'Execution date 1 is before allowed window 2',
        'Execution date 9 is after allowed window 5',
        'open_checkout_hash is required to evaluate PaymentReference '
        'constraints',
        'PaymentReference mismatch: expected open checkout hash X, got Y',
        'Pre-set payee mismatch: expected Acme, got Bogus',
        'Pre-set amount mismatch: expected 5, got 9',
        'Pre-set payment_instrument mismatch',
        'Pre-set execution_date mismatch: expected 1, got 2',
        'payment.agent_recurrence requires payment.amount_range constraint',
        'payment.agent_recurrence requires payment.budget constraint',
        'Empty cart does not satisfy line_items constraint',
        'Missing merchant in checkout',
        'Merchant Bogus not in allowed list',
    ]
    for message in representative_messages:
        assert classify_violation(message) is not MandateErrorCode.UNKNOWN, (
            f'unmapped: {message!r}'
        )


# ── merchant_matches sanity (used in fixtures above) ──────────────────────


def test_merchant_matches_helper_smoke():
    # Defensive: guards against changes to merchant_matches accidentally
    # breaking our end-to-end test above.
    assert merchant_matches(
        Merchant(id='m-1', name='A'), Merchant(id='m-1', name='B')
    )
