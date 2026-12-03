"""HMAC-SHA256 request signatures (same idea as GitHub webhooks)."""

from __future__ import annotations

import hashlib
import hmac

PREFIX = "sha256="


def sign(secret: str, body: bytes) -> str:
    """Return the value for the ``X-Signature`` header."""
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return PREFIX + digest


def verify(secret: str, body: bytes, header_value: str) -> bool:
    """Constant-time comparison of the expected and the received signature."""
    if not header_value:
        return False
    return hmac.compare_digest(sign(secret, body), header_value.strip())
