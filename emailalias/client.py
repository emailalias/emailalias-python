from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import requests

from .errors import (
    AuthenticationError,
    EmailAliasError,
    NotFoundError,
    RateLimitError,
)

DEFAULT_BASE_URL = "https://emailalias.io"


class Client:
    """Synchronous client for the EmailAlias REST API.

    >>> from emailalias import Client
    >>> client = Client(api_key="ea_live_xxx")
    >>> client.list_aliases()
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        session: Optional[requests.Session] = None,
    ):
        if not api_key:
            raise ValueError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()

    # ── Low-level transport ──────────────────────────────────────────────
    def _request(self, method: str, path: str, json: Any = None) -> Any:
        url = f"{self.base_url}{path}"
        res = self._session.request(
            method,
            url,
            json=json,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
            },
            timeout=self.timeout,
        )

        if res.status_code == 204:
            return None

        try:
            body = res.json()
        except ValueError:
            body = {"detail": res.text}

        if not res.ok:
            detail = body.get("detail") if isinstance(body, dict) else None
            message = detail if isinstance(detail, str) else str(body)
            cls = {
                401: AuthenticationError,
                404: NotFoundError,
                429: RateLimitError,
            }.get(res.status_code, EmailAliasError)
            raise cls(message, status=res.status_code)

        return body

    # ── Aliases ───────────────────────────────────────────────────────────
    def list_aliases(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/api/aliases")

    def create_alias(
        self,
        alias_type: str = "random",
        label: Optional[str] = None,
        domain: Optional[str] = None,
        destination_email: Optional[str] = None,
        custom_code: Optional[str] = None,
        tag: Optional[str] = None,
        display_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {"alias_type": alias_type}
        if label is not None:
            body["label"] = label
        if domain is not None:
            body["domain"] = domain
        if destination_email is not None:
            body["destination_email"] = destination_email
        if custom_code is not None:
            body["custom_code"] = custom_code
        if tag is not None:
            body["tag"] = tag
        if display_name is not None:
            body["display_name"] = display_name
        return self._request("POST", "/api/aliases", json=body)

    def update_alias(
        self,
        alias_id: str,
        *,
        active: Optional[bool] = None,
        label: Optional[str] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if active is not None:
            body["active"] = active
        if label is not None:
            body["label"] = label
        return self._request("PATCH", f"/api/aliases/{alias_id}", json=body)

    def update_alias_display_name(
        self, alias_id: str, display_name: Optional[str]
    ) -> Dict[str, Any]:
        """Schedule a display-name change for an alias (Premium-only).

        Edits go through a 24-hour cooldown — the new value lands in
        ``display_name_pending`` and promotes to ``display_name`` 24h after
        the most recent edit. Capped at 3 edits per rolling 24h per alias.
        Pass ``None`` (or empty string) to clear the name; clearing follows
        the same cooldown.

        Brand-impersonation patterns (PayPal, Apple, banks, etc.) are
        rejected with 400 after homoglyph/leetspeak normalisation.
        """
        return self._request(
            "PATCH",
            f"/api/aliases/{alias_id}/display-name",
            json={"display_name": display_name},
        )

    def delete_alias(self, alias_id: str) -> None:
        """Delete an alias. It stays in Recently deleted for 30 days, where
        :meth:`restore_alias` can bring it back with the same address."""
        self._request("DELETE", f"/api/aliases/{alias_id}")

    def list_deleted_aliases(self) -> List[Dict[str, Any]]:
        """Recently deleted aliases that can still be restored, with ``expires_at``."""
        return self._request("GET", "/api/aliases/deleted")

    def restore_alias(self, deleted_id: str) -> Dict[str, Any]:
        """Restore a recently deleted alias with its original address and settings."""
        return self._request("POST", f"/api/aliases/deleted/{deleted_id}/restore")

    def delete_alias_forever(self, deleted_id: str) -> None:
        """Delete a recently deleted alias for good, releasing the address now."""
        self._request("DELETE", f"/api/aliases/deleted/{deleted_id}")

    def import_aliases(
        self,
        content: str,
        default_destination: Optional[str] = None,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Import aliases on your own verified custom domains (Premium) from the
        text of a CSV or JSON file, e.g. a SimpleLogin or addy.io export.

        With ``dry_run=True`` (the default) nothing is created and each row comes
        back as ``create`` or ``skip`` with a reason; call again with
        ``dry_run=False`` to create them. Up to 500 rows per import, 5 a day.
        """
        payload: Dict[str, Any] = {"content": content, "dry_run": dry_run}
        if default_destination is not None:
            payload["default_destination"] = default_destination
        return self._request("POST", "/api/aliases/import", json=payload)

    def list_alias_contacts(
        self, alias_id: str, q: Optional[str] = None, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Addresses this alias can send to: people whose mail to it was
        forwarded, most recent first. ``limit`` is 1-50."""
        params: Dict[str, Any] = {"limit": limit}
        if q:
            params["q"] = q
        return self._request("GET", f"/api/aliases/{alias_id}/contacts?{urlencode(params)}")

    def list_available_domains(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/api/aliases/domains")

    # ── Destinations ──────────────────────────────────────────────────────
    def list_destinations(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/api/destinations")

    def add_destination(self, email: str) -> Dict[str, Any]:
        return self._request("POST", "/api/destinations", json={"email": email})

    def resend_destination_verification(self, destination_id: str) -> Dict[str, Any]:
        return self._request("POST", f"/api/destinations/{destination_id}/resend")

    def delete_destination(self, destination_id: str) -> None:
        self._request("DELETE", f"/api/destinations/{destination_id}")

    # ── Send email ────────────────────────────────────────────────────────
    def send_email(
        self,
        alias_id: str,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send from an alias on your own custom domain to someone who has
        already emailed that alias (see :meth:`list_alias_contacts`). Needs
        Premium paid for at least 3 days; new accounts start at 10 emails a day."""
        payload: Dict[str, Any] = {
            "alias_id": alias_id,
            "to_email": to_email,
            "subject": subject,
            "body": body,
        }
        if html_body is not None:
            payload["html_body"] = html_body
        return self._request("POST", "/api/send-email", json=payload)

    # ── Custom Domains ────────────────────────────────────────────────────
    def list_domains(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/api/domains")

    def add_domain(self, domain_name: str) -> Dict[str, Any]:
        return self._request("POST", "/api/domains", json={"domain_name": domain_name})

    def verify_domain(self, domain_id: str) -> Dict[str, Any]:
        return self._request("POST", f"/api/domains/{domain_id}/verify")

    def delete_domain(self, domain_id: str) -> None:
        self._request("DELETE", f"/api/domains/{domain_id}")

    def set_catch_all(
        self,
        domain_id: str,
        catch_all: bool,
        destination: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Enable or disable catch-all on a verified custom domain (Premium-only).

        When enabling, ``destination`` must be the user's primary email or a
        verified forwarding destination they own — that inbox receives every
        alias the catch-all auto-creates. Defaults to the primary email when
        omitted. Disabling clears the stored destination.
        """
        payload: Dict[str, Any] = {"catch_all": catch_all}
        if destination is not None:
            payload["destination"] = destination
        return self._request(
            "PATCH", f"/api/domains/{domain_id}/catch-all", json=payload
        )

    def disable_catch_all_aliases(self, domain_id: str) -> Dict[str, Any]:
        """Bulk-disable every active alias catch-all auto-created on a domain.

        Sets them inactive (forwarding stops) without deleting them, and leaves
        hand-created aliases and the catch-all setting itself untouched.
        Idempotent. Returns ``{"disabled": <count>}``.
        """
        return self._request(
            "POST", f"/api/domains/{domain_id}/catch-all/disable-aliases"
        )

    # ── Prefix rules (Premium, verified custom domains) ───────────────────
    def list_domain_prefixes(self, domain_id: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/api/domains/{domain_id}/prefixes")

    def add_domain_prefix(
        self,
        domain_id: str,
        prefix: str,
        destination_email: Optional[str] = None,
        extra_destinations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Mail to ``prefix/anything@domain`` (or ``prefix+anything@``) creates
        an alias on its first email, forwarding to ``destination_email``."""
        payload: Dict[str, Any] = {"prefix": prefix}
        if destination_email is not None:
            payload["destination_email"] = destination_email
        if extra_destinations is not None:
            payload["extra_destinations"] = extra_destinations
        return self._request("POST", f"/api/domains/{domain_id}/prefixes", json=payload)

    def update_domain_prefix(
        self,
        domain_id: str,
        prefix_id: str,
        destination_email: Optional[str] = None,
        extra_destinations: Optional[List[str]] = None,
        active: Optional[bool] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}
        if destination_email is not None:
            payload["destination_email"] = destination_email
        if extra_destinations is not None:
            payload["extra_destinations"] = extra_destinations
        if active is not None:
            payload["active"] = active
        return self._request(
            "PATCH", f"/api/domains/{domain_id}/prefixes/{prefix_id}", json=payload
        )

    def delete_domain_prefix(self, domain_id: str, prefix_id: str) -> None:
        self._request("DELETE", f"/api/domains/{domain_id}/prefixes/{prefix_id}")

    # ── Sender filters (Premium) ──────────────────────────────────────────
    def list_sender_filters(self) -> Dict[str, Any]:
        """Returns ``{"allow": [...], "block": [...]}``."""
        return self._request("GET", "/api/sender-filters")

    def add_sender_filter(
        self, pattern: str, list_type: str, alias_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Allow or block an email address or domain. ``list_type`` is
        ``"allow"`` or ``"block"``; pass ``alias_id`` to block on one alias only."""
        payload: Dict[str, Any] = {"pattern": pattern, "list_type": list_type}
        if alias_id is not None:
            payload["alias_id"] = alias_id
        return self._request("POST", "/api/sender-filters", json=payload)

    def delete_sender_filter(self, filter_id: str) -> None:
        self._request("DELETE", f"/api/sender-filters/{filter_id}")

    # ── Mail rules and webhooks (Premium) ─────────────────────────────────
    def list_rules(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/api/rules")

    def create_rule(
        self,
        name: str,
        conditions: List[Dict[str, str]],
        actions: List[Dict[str, str]],
        match_mode: str = "all",
        active: bool = True,
    ) -> Dict[str, Any]:
        """Create a rule. Conditions: ``{"field": "sender"|"subject"|"alias",
        "op": "contains"|"equals"|"starts_with"|"ends_with", "value": ...}``.
        Actions: ``{"type": "block"|"forward_to"|"subject_prefix"|"webhook",
        "value": ...}``. Use :func:`emailalias.verify_webhook_signature` in your
        webhook receiver."""
        return self._request(
            "POST",
            "/api/rules",
            json={
                "name": name,
                "active": active,
                "match_mode": match_mode,
                "conditions": conditions,
                "actions": actions,
            },
        )

    def update_rule(self, rule_id: str, **fields: Any) -> Dict[str, Any]:
        """Change any of ``name``, ``active``, ``match_mode``, ``conditions``, ``actions``."""
        allowed = {"name", "active", "match_mode", "conditions", "actions"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValueError(f"Unknown rule field(s): {', '.join(sorted(unknown))}")
        return self._request("PATCH", f"/api/rules/{rule_id}", json=fields)

    def delete_rule(self, rule_id: str) -> None:
        self._request("DELETE", f"/api/rules/{rule_id}")

    def reorder_rules(self, rule_ids: List[str]) -> List[Dict[str, Any]]:
        """Set the order rules run in; pass every rule id exactly once."""
        return self._request("POST", "/api/rules/reorder", json={"ids": rule_ids})

    def rotate_rule_secret(self, rule_id: str) -> Dict[str, Any]:
        return self._request("POST", f"/api/rules/{rule_id}/rotate-secret")

    def test_rule_webhook(self, rule_id: str) -> Dict[str, Any]:
        """Send a test event to the rule's webhook URLs; returns each result."""
        return self._request("POST", f"/api/rules/{rule_id}/test-webhook")

    # ── Analytics ─────────────────────────────────────────────────────────
    def get_dashboard_stats(self) -> Dict[str, Any]:
        return self._request("GET", "/api/analytics/dashboard")

    def list_logs(self, page: int = 1, per_page: int = 25) -> Dict[str, Any]:
        return self._request(
            "GET", f"/api/analytics/logs?page={page}&per_page={per_page}"
        )

    def list_exposure_events(
        self, page: int = 1, per_page: int = 25
    ) -> Dict[str, Any]:
        return self._request(
            "GET", f"/api/analytics/exposure?page={page}&per_page={per_page}"
        )

    def get_log(self, log_id: str) -> Dict[str, Any]:
        """One log entry, with block or failure reason and removed trackers."""
        return self._request("GET", f"/api/analytics/logs/{log_id}")

    def release_held_email(self, log_id: str) -> Dict[str, Any]:
        """Deliver an email that was blocked as spam and is still held (15 days)."""
        return self._request("POST", f"/api/analytics/logs/{log_id}/release")

    def resend_failed_email(self, log_id: str) -> Dict[str, Any]:
        """Resend a failed forward from its kept copy (Keep a copy must be on)."""
        return self._request("POST", f"/api/analytics/logs/{log_id}/resend")

    def delete_log(self, log_id: str) -> None:
        self._request("DELETE", f"/api/analytics/logs/{log_id}")

    def delete_logs(self, log_ids: List[str]) -> Dict[str, Any]:
        """Delete up to 500 log entries; returns ``{"deleted": n}``."""
        return self._request("POST", "/api/analytics/logs/delete-bulk", json={"ids": log_ids})
