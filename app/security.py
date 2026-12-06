"""Hashing of caller identifiers and IPs (stdlib only). Raw values are never stored or displayed."""
from __future__ import annotations

import hashlib
import hmac


def hash_value(value: str, salt: str) -> str:
    """Keyed hash (HMAC-SHA256)."""
    return hmac.new(salt.encode(), (value or "").strip().encode(), hashlib.sha256).hexdigest()
