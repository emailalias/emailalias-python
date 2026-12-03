# emailalias-python

Official Python client for the [EmailAlias.io](https://emailalias.io) REST API.

API access is a **Premium** feature. Generate a key from **Settings → API Keys** in the web dashboard.

## Install

```bash
pip install emailalias
```

Or from source:

```bash
pip install git+https://github.com/emailalias/emailalias-python.git
```

## Quick start

```python
from emailalias import Client

client = Client(api_key="ea_live_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")

# Create an alias
alias = client.create_alias(alias_type="random", label="Shopping")
print(alias["alias_email"])   # e.g. "x7k9m@email91.com"

# List aliases
for a in client.list_aliases():
    print(a["alias_email"], "→", a["destination_email"])

# Forward to a verified additional destination
alias = client.create_alias(
    alias_type="custom",
    custom_code="work-signup",
    label="Work",
    destination_email="work@mycompany.com",  # must be verified on your account first
)

# Reply from an alias on your own custom domain (Premium) to someone who has
# already emailed it. list_alias_contacts() returns the allowed recipients.
contacts = client.list_alias_contacts(alias_id=alias["id"])
client.send_email(
    alias_id=alias["id"],
    to_email=contacts[0]["email"],
    subject="Hello",
    body="Sent from my alias.",
)

# Disable an alias
client.update_alias(alias_id=alias["id"], active=False)
```

## Error handling

```python
from emailalias import Client, AuthenticationError, RateLimitError

client = Client(api_key="ea_live_xxx")
try:
    client.list_aliases()
except AuthenticationError:
    # Invalid key, or account is no longer Premium
    ...
except RateLimitError:
    # Too many requests (60 a minute per API key): wait for the Retry-After
    # header (seconds) when present, then retry
    ...
```

## Configuration

```python
client = Client(
    api_key="ea_live_xxx",
    base_url="https://emailalias.io",  # override for staging/self-host
    timeout=30.0,
)
```

## Available methods

| Method | Endpoint |
|---|---|
| `list_aliases()` | `GET /api/aliases` |
| `create_alias(...)` | `POST /api/aliases` |
| `update_alias(id, active=, label=)` | `PATCH /api/aliases/{id}` |
| `update_alias_display_name(id, display_name)` | `PATCH /api/aliases/{id}/display-name` |
| `delete_alias(id)` | `DELETE /api/aliases/{id}` |
| `list_available_domains()` | `GET /api/aliases/domains` |
| `list_destinations()` | `GET /api/destinations` |
| `add_destination(email)` | `POST /api/destinations` |
| `resend_destination_verification(id)` | `POST /api/destinations/{id}/resend` |
| `delete_destination(id)` | `DELETE /api/destinations/{id}` |
| `send_email(alias_id, to_email, subject, body, html_body=)` | `POST /api/send-email` |
| `list_domains()` | `GET /api/domains` |
| `add_domain(name)` | `POST /api/domains` |
| `verify_domain(id)` | `POST /api/domains/{id}/verify` |
| `delete_domain(id)` | `DELETE /api/domains/{id}` |
| `set_catch_all(id, catch_all, destination=None)` | `PATCH /api/domains/{id}/catch-all` |
| `disable_catch_all_aliases(id)` | `POST /api/domains/{id}/catch-all/disable-aliases` |
| `get_dashboard_stats()` | `GET /api/analytics/dashboard` |
| `list_logs(page=, per_page=)` | `GET /api/analytics/logs` |
| `list_exposure_events(page=, per_page=)` | `GET /api/analytics/exposure` |
| `list_deleted_aliases()` | `GET /api/aliases/deleted` |
| `restore_alias(deleted_id)` | `POST /api/aliases/deleted/{id}/restore` |
| `delete_alias_forever(deleted_id)` | `DELETE /api/aliases/deleted/{id}` |
| `import_aliases(content, default_destination=None, dry_run=True)` | `POST /api/aliases/import` |
| `list_alias_contacts(alias_id, q=None, limit=20)` | `GET /api/aliases/{id}/contacts` |
| `list_domain_prefixes(domain_id)` | `GET /api/domains/{id}/prefixes` |
| `add_domain_prefix(domain_id, prefix, destination_email=None, extra_destinations=None)` | `POST /api/domains/{id}/prefixes` |
| `update_domain_prefix(domain_id, prefix_id, destination_email=, extra_destinations=, active=)` | `PATCH /api/domains/{id}/prefixes/{prefix_id}` |
| `delete_domain_prefix(domain_id, prefix_id)` | `DELETE /api/domains/{id}/prefixes/{prefix_id}` |
| `list_sender_filters()` | `GET /api/sender-filters` |
| `add_sender_filter(pattern, list_type, alias_id=None)` | `POST /api/sender-filters` |
| `delete_sender_filter(filter_id)` | `DELETE /api/sender-filters/{id}` |
| `list_rules()` | `GET /api/rules` |
| `create_rule(name, conditions, actions, match_mode="all", active=True)` | `POST /api/rules` |
| `update_rule(rule_id, **fields)` | `PATCH /api/rules/{id}` |
| `delete_rule(rule_id)` | `DELETE /api/rules/{id}` |
| `reorder_rules(rule_ids)` | `POST /api/rules/reorder` |
| `rotate_rule_secret(rule_id)` | `POST /api/rules/{id}/rotate-secret` |
| `test_rule_webhook(rule_id)` | `POST /api/rules/{id}/test-webhook` |
| `get_log(log_id)` | `GET /api/analytics/logs/{id}` |
| `release_held_email(log_id)` | `POST /api/analytics/logs/{id}/release` |
| `resend_failed_email(log_id)` | `POST /api/analytics/logs/{id}/resend` |
| `delete_log(log_id)` | `DELETE /api/analytics/logs/{id}` |
| `delete_logs(log_ids)` | `POST /api/analytics/logs/delete-bulk` |

## Verifying rule webhooks

Mail rules can POST a signed JSON summary (never the email body) to your https URL. Check the signature with the rule's `webhook_secret` and the **raw** request body:

```python
from emailalias import verify_webhook_signature

ok = verify_webhook_signature(
    secret=RULE_WEBHOOK_SECRET,
    timestamp=request.headers["X-EmailAlias-Timestamp"],
    body=request.get_data(),  # raw bytes, before JSON parsing
    signature=request.headers["X-EmailAlias-Signature"],
)
```

Timestamps older than 5 minutes are rejected by default (`tolerance_seconds=None` turns that off).

Full API reference: <https://emailalias.io/documentation>

## License

MIT
