"""Pure security helpers (no heavy imports, unit-testable).

Used by auth/trade/diag routes and credential storage.
"""
import os

SENSITIVE_CREDENTIAL_KEYS = {
    "shioaji_api_key",
    "shioaji_secret_key",
    "shioaji_ca_password",
    "shioaji_ca_base64",
    "max_api_key",
    "max_api_secret",
}

MASK_PREFIX = "••••"


def parse_email_list(raw):
    """Parse a comma/space separated env value into a lowercase email set."""
    if not raw:
        return set()
    parts = []
    for chunk in str(raw).replace(";", ",").split(","):
        parts.extend(chunk.split())
    return {p.strip().lower() for p in parts if p.strip()}


def allowed_emails():
    return parse_email_list(os.getenv("ALLOWED_EMAILS"))


def admin_emails():
    admins = parse_email_list(os.getenv("ADMIN_EMAILS"))
    # Single-operator default: admins fall back to the allowlist.
    return admins or allowed_emails()


def is_allowed(email):
    """Fail closed: no allowlist configured means nobody may log in."""
    allow = allowed_emails()
    return bool(email) and bool(allow) and email.strip().lower() in allow


def is_admin(email):
    admins = admin_emails()
    return bool(email) and bool(admins) and email.strip().lower() in admins


def mask_value(value):
    if not value:
        return ""
    text = str(value)
    if len(text) <= 4:
        return MASK_PREFIX
    return MASK_PREFIX + text[-4:]


def is_masked(value):
    return isinstance(value, str) and value.startswith(MASK_PREFIX)


def mask_credentials(creds):
    """Return a copy safe to send to the frontend."""
    if not isinstance(creds, dict):
        return {}
    masked = dict(creds)
    for key in SENSITIVE_CREDENTIAL_KEYS:
        if masked.get(key):
            masked[key] = mask_value(masked[key])
    return masked


def merge_credentials(existing, incoming):
    """Merge a settings save into stored credentials.

    Masked or empty sensitive values keep the stored secret, so the
    settings page (which pre-fills from the masked /auth/me response)
    can never overwrite a real secret with its mask. Non-sensitive
    flags already stored (auto_trade_enabled, simulation_mode, ...)
    survive a save that does not mention them.
    """
    merged = dict(existing) if isinstance(existing, dict) else {}
    if not isinstance(incoming, dict):
        return merged
    for key, value in incoming.items():
        if key in SENSITIVE_CREDENTIAL_KEYS and (not value or is_masked(value)):
            continue
        merged[key] = value
    return merged


def resolve_target_user(requested_user_id, current_user, system_account_ids):
    """Return the user whose data may be read, or None if forbidden.

    A user may read their own data and the read-only system strategy
    accounts (dashboard mirror view). Anyone else is forbidden.
    """
    if not requested_user_id or requested_user_id == current_user:
        return current_user
    if requested_user_id in set(system_account_ids or []):
        return requested_user_id
    return None
