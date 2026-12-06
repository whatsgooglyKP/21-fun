"""Request signature validation for the optional phone adapter."""
from __future__ import annotations

import base64
import hashlib
import hmac
from typing import Mapping


def twilio_signature(auth_token: str, url: str, params: Mapping[str, str] | None = None) -> str:
    s = url
    for k in sorted((params or {}).keys()):
        s += k + str(params[k])
    mac = hmac.new(auth_token.encode(), s.encode(), hashlib.sha1).digest()
    return base64.b64encode(mac).decode()


def valid_twilio_signature(auth_token: str, url: str, params: Mapping[str, str] | None, signature: str) -> bool:
    if not auth_token or not signature:
        return False
    return hmac.compare_digest(twilio_signature(auth_token, url, params), signature)
