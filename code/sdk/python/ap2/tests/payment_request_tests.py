# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for W3C Payment Request API models."""

import json

import pytest
from pydantic import ValidationError

from ap2.models.payment_request import PaymentCurrencyAmount


@pytest.mark.parametrize(
    "value",
    ["0", "1", "1.5", "25.50", "1000", "0.01", "-5.99", "-0", "999999.99"],
)
def test_payment_currency_amount_accepts_valid_decimal_monetary_value(value):
    """The W3C spec valid decimal monetary values must be accepted."""
    amount = PaymentCurrencyAmount(currency="USD", value=value)
    assert amount.value == value


@pytest.mark.parametrize(
    "value",
    [
        "",  # empty string
        "abc",  # not numeric
        "1.5.6",  # multiple decimal points
        "1,50",  # comma separator
        "1.5e2",  # scientific notation
        "+5",  # explicit positive sign not permitted
        ".5",  # missing integer part
        "5.",  # trailing dot
        " 1.00",  # leading whitespace
        "1.00 ",  # trailing whitespace
        "--1",  # double minus
    ],
)
def test_payment_currency_amount_rejects_invalid_decimal_monetary_value(value):
    """Values that don't match the W3C decimal monetary value regex are rejected."""
    with pytest.raises(ValidationError):
        PaymentCurrencyAmount(currency="USD", value=value)


def test_payment_currency_amount_rejects_non_string_value():
    """Numeric literals are rejected to force explicit string formatting.

    This prevents callers from silently propagating binary-float rounding
    errors into the wire format.
    """
    with pytest.raises(ValidationError):
        PaymentCurrencyAmount(currency="USD", value=1.5)  # type: ignore[arg-type]


def test_payment_currency_amount_serializes_value_as_string():
    """The JSON wire form must expose `value` as a string, per the W3C spec."""
    amount = PaymentCurrencyAmount(currency="USD", value="25.50")
    payload = json.loads(amount.model_dump_json())
    assert payload == {"currency": "USD", "value": "25.50"}


def test_payment_currency_amount_round_trips_through_json():
    """A model built from JSON should equal one built from kwargs."""
    original = PaymentCurrencyAmount(currency="EUR", value="42.00")
    round_tripped = PaymentCurrencyAmount.model_validate_json(
        original.model_dump_json()
    )
    assert round_tripped == original
