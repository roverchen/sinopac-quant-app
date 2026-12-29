"""Pool-age decision: wakeup must scan pools older than 20h before trading."""
import os, sys, types
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime, timedelta

# Stub heavy imports so the pure function can be imported standalone.
for name in ["schedule", "api.services.email_service",
             "api.services.quant_service", "api.services.shioaji_service",
             "api.services.storage_service", "api.services.strategy_accounts"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["api.services.email_service"].notify_trade = lambda *a, **k: None
sys.modules["api.services.quant_service"].get_cached_pool = lambda m: None
sys.modules["api.services.quant_service"].run_market_scan = lambda m: None
sys.modules["api.services.shioaji_service"].ShioajiService = object
sys.modules["api.services.storage_service"].get_all_users_for_notifications = lambda: []
sys.modules["api.services.storage_service"].get_user_trade_logs = lambda *a: []
for fn in ["get_strategy_account", "list_strategy_accounts", "supports_market"]:
    setattr(sys.modules["api.services.strategy_accounts"], fn, lambda *a: None)

from api.services.auto_trade_service import pool_needs_scan

NOW = datetime(2026, 12, 29, 23, 20)

def pool(age_hours):
    return {"results": [{"symbol": "2308"}],
            "timestamp": (NOW - timedelta(hours=age_hours)).isoformat()}

def test_missing_pool_needs_scan():
    assert pool_needs_scan(None, NOW)
    assert pool_needs_scan({}, NOW)
    assert pool_needs_scan({"results": []}, NOW)

def test_fresh_pool_skips_scan():
    assert not pool_needs_scan(pool(1), NOW)
    assert not pool_needs_scan(pool(19.9), NOW)

def test_previous_night_pool_scans():
    # Prod regression 2026-12-29: pool 23h51m old at wakeup, old >24h
    # check skipped the scan and regime stayed null.
    assert pool_needs_scan(pool(23.85), NOW)
    assert pool_needs_scan(pool(21), NOW)

def test_bad_timestamp_scans():
    assert pool_needs_scan({"results": [1], "timestamp": "garbage"}, NOW)
    assert pool_needs_scan({"results": [1]}, NOW)
