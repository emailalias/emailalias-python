from .client import Client
from .errors import EmailAliasError, AuthenticationError, RateLimitError, NotFoundError
from .webhooks import verify_webhook_signature

__all__ = [
    "Client",
    "EmailAliasError",
    "AuthenticationError",
    "RateLimitError",
    "NotFoundError",
    "verify_webhook_signature",
]
__version__ = "1.2.0"
