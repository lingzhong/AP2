"""Root SD-JWT primitive (RFC 9901).

This module owns the root, issuer-signed SD-JWT: the very first token in a
delegation chain. It exposes:

- ``create(payload, issuer_key, sd=None)`` — sign an SD-JWT.
- ``verify(token, issuer_public_key, ...)`` — verify signature and resolve
  disclosures into a plain ``dict``.
"""

from __future__ import annotations

from typing import Any

from ap2.sdk.disclosure_metadata import DisclosureMetadata
from ap2.sdk.sdjwt import common
from jwcrypto.jwk import JWK
from pydantic import BaseModel
from sd_jwt.issuer import SDJWTIssuer


def create(
    payload: BaseModel,
    issuer_key: JWK,
    iss: str,
    sd: DisclosureMetadata | None = None,
    add_decoy_claims: bool = False,
    serialization_format: str = 'compact',
) -> SDJWTIssuer:
    """Sign a root SD-JWT for ``payload``.

    The claim is wrapped under ``delegate_payload`` so the same resolver logic
    works for both root tokens and KB-SD-JWT[+KB] hops. No ``sd_hash``,
    ``iat``, ``aud``, or ``nonce`` is injected — those belong on KB-SD-JWTs.

    Args:
      payload: Pydantic model whose fields become the delegate payload.
      issuer_key: JWK used to sign the resulting JWT.
      iss: Issuer identifier emitted as the ``iss`` JWT claim. Verifiers use
        it to locate the issuer's JWKS (Verifiable Intent §"JWKS Endpoint
        Security"). MUST be a non-empty string.
      sd: Selective-disclosure metadata. ``None`` auto-derives from model
        annotations.
      add_decoy_claims: Add decoy ``_sd`` digests (RFC 9901 §4.2.5).
      serialization_format: SD-JWT serialization format.

    Returns:
      An ``SDJWTIssuer`` whose ``.sd_jwt_issuance`` is the compact-serialized
      SD-JWT string.
    """
    if not isinstance(iss, str) or not iss:
        raise ValueError('iss must be a non-empty string')

    delegate_claims = common.delegate_claims_from_model(payload)
    if sd is None:
        sd = DisclosureMetadata.from_model(payload)

    sd_claims = common.selectively_disclosable_claims(
        delegate_claims, sd, extra_claims={'iss': iss}
    )
    return common.issue_sd_jwt(
        claims=sd_claims,
        issuer_key=issuer_key,
        header_params=common.header_parameters(issuer_key),
        add_decoy_claims=add_decoy_claims,
        serialization_format=serialization_format,
    )


def verify(
    token: str,
    issuer_public_key: JWK,
    expected_aud: str | None = None,
    expected_nonce: str | None = None,
    expected_iss: str | None = None,
) -> dict[str, Any]:
    """Verify an SD-JWT signature and return the fully-resolved payload.

    ``issuer_public_key`` MUST be a :class:`jwcrypto.jwk.JWK`. To verify with
    a ``cryptography`` EC public key (e.g. extracted from an ``x5c`` cert),
    wrap it via ``JWK.from_pyca(pub_key)`` first.

    The verified payload MUST carry a non-empty ``iss`` claim. When
    ``expected_iss`` is provided, it MUST equal the payload's ``iss``.
    """
    payload = common.verify_signature(
        token,
        issuer_public_key,
        expected_aud=expected_aud,
        expected_nonce=expected_nonce,
    )
    common.verify_iss_claim(payload, expected_iss=expected_iss)
    return payload
