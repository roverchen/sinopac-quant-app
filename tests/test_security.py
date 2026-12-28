import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.services.security import (
    is_admin,
    is_allowed,
    mask_credentials,
    merge_credentials,
    parse_email_list,
    resolve_target_user,
)


def test_parse_email_list():
    assert parse_email_list("A@x.com, b@y.com;c@z.com") == {"a@x.com", "b@y.com", "c@z.com"}
    assert parse_email_list("") == set()
    assert parse_email_list(None) == set()


def test_allowlist_fails_closed(monkeypatch):
    monkeypatch.delenv("ALLOWED_EMAILS", raising=False)
    assert not is_allowed("owner@example.com")
    monkeypatch.setenv("ALLOWED_EMAILS", "owner@example.com")
    assert is_allowed("Owner@Example.com")
    assert not is_allowed("stranger@example.com")
    assert not is_allowed("")


def test_admin_falls_back_to_allowlist(monkeypatch):
    monkeypatch.setenv("ALLOWED_EMAILS", "owner@example.com")
    monkeypatch.delenv("ADMIN_EMAILS", raising=False)
    assert is_admin("owner@example.com")
    monkeypatch.setenv("ADMIN_EMAILS", "boss@example.com")
    assert not is_admin("owner@example.com")
    assert is_admin("boss@example.com")


def test_mask_credentials():
    masked = mask_credentials({
        "shioaji_api_key": "ABCDEFGH1234",
        "max_api_secret": "xy",
        "auto_trade_enabled": True,
        "simulation_mode": False,
    })
    assert masked["shioaji_api_key"] == "••••1234"
    assert masked["max_api_secret"] == "••••"
    assert masked["auto_trade_enabled"] is True
    assert masked["simulation_mode"] is False


def test_merge_keeps_secret_when_masked_or_empty():
    existing = {"shioaji_api_key": "REALKEY1234", "auto_trade_enabled": True}
    merged = merge_credentials(existing, {"shioaji_api_key": "••••1234"})
    assert merged["shioaji_api_key"] == "REALKEY1234"
    assert merged["auto_trade_enabled"] is True
    merged = merge_credentials(existing, {"shioaji_api_key": ""})
    assert merged["shioaji_api_key"] == "REALKEY1234"
    merged = merge_credentials(existing, {"shioaji_api_key": "NEWKEY9999"})
    assert merged["shioaji_api_key"] == "NEWKEY9999"


def test_resolve_target_user():
    system = ["system_auto", "system_eric"]
    assert resolve_target_user(None, "me@x.com", system) == "me@x.com"
    assert resolve_target_user("me@x.com", "me@x.com", system) == "me@x.com"
    assert resolve_target_user("system_auto", "me@x.com", system) == "system_auto"
    assert resolve_target_user("other@x.com", "me@x.com", system) is None
