import hashlib
import hmac
import time
from typing import Optional, Union


def verify_webhook_signature(
    secret: str,
    timestamp: str,
    body: Union[bytes, str],
    signature: str,
    tolerance_seconds: Optional[int] = 300,
) -> bool:
    """Check that a rule webhook really came from EmailAlias.

    Pass the rule's ``webhook_secret``, the ``X-EmailAlias-Timestamp`` and
    ``X-EmailAlias-Signature`` headers, and the raw request body (before any
    JSON parsing). Returns False for a wrong signature, or for a timestamp
    older than ``tolerance_seconds`` (set it to None to skip that check).
    """
    if isinstance(body, str):
        body = body.encode()
    if tolerance_seconds is not None:
        try:
            if abs(time.time() - int(timestamp)) > tolerance_seconds:
                return False
        except (TypeError, ValueError):
            return False
    expected = "sha256=" + hmac.new(
        secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature or "")
