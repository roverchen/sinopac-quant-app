import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("JWT_SECRET", "test-only-secret-at-least-32-chars-long")

import pytest
from fastapi import HTTPException

from api.routes import diag
from api.services.auto_trade_service import pool_needs_scan
from api.services import storage_service


def test_scan_status_endpoint_auth(monkeypatch):
    monkeypatch.setattr(diag, "AGENT_READ_TOKEN", "correct-token")
    with pytest.raises(HTTPException) as exc:
        diag._require_agent_token("wrong")
    assert exc.value.status_code == 401
    paths = {r.path for r in diag.router.routes}
    assert "/diag/agent/scan-status" in paths


def test_scan_status_view_shape_and_age():
    now = datetime(2026, 12, 31, 6, 0)
    stored = {"TW": {"status": "error", "trigger": "wakeup",
                     "last_attempt_at": "2026-12-30T23:20:00",
                     "last_success_at": None, "duration_seconds": 301.0,
                     "result_count": None, "error_type": "TimeoutError",
                     "error_message": "timed out"}}
    pools = {"TW": {"timestamp": (now - timedelta(hours=55)).isoformat(),
                    "results": [1], "regime": None, "is_partial": True},
             "US": {"timestamp": now.isoformat(), "results": [1],
                    "regime": {"above_ma200": False}},
             "CRYPTO": {}}
    view = diag._scan_status_view(stored, pools, now=now)
    assert view["TW"]["status"] == "error"
    assert view["TW"]["error_type"] == "TimeoutError"
    assert view["TW"]["pool_age_hours"] == 55.0
    assert view["TW"]["pool_is_partial"] is True
    assert view["TW"]["regime_present"] is False
    assert view["US"]["regime_present"] is True
    assert view["CRYPTO"]["pool_age_hours"] is None


def test_partial_pool_needs_scan_even_when_fresh():
    now = datetime(2026, 12, 31, 6, 0)
    fresh_partial = {"results": [1], "timestamp": now.isoformat(),
                     "is_partial": True}
    fresh_full = {"results": [1], "timestamp": now.isoformat(),
                  "is_partial": False}
    assert pool_needs_scan(fresh_partial, now) is True
    assert pool_needs_scan(fresh_full, now) is False


def test_scan_status_memory_roundtrip(monkeypatch):
    monkeypatch.setattr(storage_service, "get_db", lambda: None)
    storage_service._scan_status_memory.clear()
    storage_service.save_scan_status("TW", {
        "status": "error", "trigger": "wakeup",
        "error_message": "x" * 500, "secret_field": "must-not-persist"})
    got = storage_service.get_scan_status()["TW"]
    assert got["status"] == "error"
    assert len(got["error_message"]) == 300
    assert "secret_field" not in got
