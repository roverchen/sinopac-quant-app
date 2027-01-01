import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("JWT_SECRET", "test-only-secret-at-least-32-chars-long")

import pytest
from fastapi import HTTPException

from api.routes import diag
from api.services import storage_service
from api.services.auto_trade_service import resolve_trade_prices

RATE = 32.0


def test_us_divergence_same_currency():
    # Prod 2026-12-31 DOW: pool entry 26.67 USD, live price ~853 TWD.
    # Old code compared 853 vs 26.67 -> ~3100% divergence, skipped buy.
    p = resolve_trade_prices("US", "DOW", 26.67, 853.44, RATE)
    assert p["divergence"] < 0.03
    assert p["entry_price_twd"] == 853.44
    assert p["native_currency"] == "USD"
    assert abs(p["order_price_native"] - 26.67) < 0.01
    # Sizing: TWD budget / TWD price, not inflated ~32x.
    assert int(10000 / p["entry_price_twd"]) == 11


def test_us_no_live_price_uses_pool_usd_converted():
    p = resolve_trade_prices("US", "DOW", 26.67, None, RATE)
    assert p["divergence"] is None
    assert abs(p["entry_price_twd"] - 26.67 * RATE) < 0.01
    assert abs(p["order_price_native"] - 26.67) < 0.01


def test_us_real_divergence_still_detected():
    p = resolve_trade_prices("US", "DOW", 26.67, 26.67 * RATE * 1.10, RATE)
    assert p["divergence"] > 0.03


def test_tw_unchanged():
    p = resolve_trade_prices("TW", "2308", 1000.0, 1010.0, RATE)
    assert p["entry_price_twd"] == 1010.0
    assert p["order_price_native"] == 1010.0
    assert p["native_currency"] == "TWD"
    assert abs(p["divergence"] - 0.01) < 1e-9


def test_crypto_twd_pair_unchanged():
    # Pool CRYPTO entry already TWD; live price TWD; native TWD.
    p = resolve_trade_prices("CRYPTO", "bnbtwd", 20000.0, 20200.0, RATE)
    assert p["entry_price_twd"] == 20200.0
    assert p["order_price_native"] == 20200.0
    assert p["native_currency"] == "TWD"


def test_trade_decision_memory_roundtrip(monkeypatch):
    monkeypatch.setattr(storage_service, "get_db", lambda: None)
    storage_service._trade_decisions_memory.clear()
    storage_service.save_trade_decision("US", {
        "strategy_user_id": "system_auto", "trigger": "wakeup",
        "outcome": "skipped", "reason": "x" * 500,
        "candidate_symbol": "DOW", "candidate_score": 73.9,
        "gate_ok": True, "secret_field": "must-not-persist"})
    rows = storage_service.get_trade_decisions()["US"]
    assert rows[0]["candidate_symbol"] == "DOW"
    assert rows[0]["outcome"] == "skipped"
    assert len(rows[0]["reason"]) == 300
    assert "secret_field" not in rows[0]


def test_trade_decisions_endpoint_auth(monkeypatch):
    monkeypatch.setattr(diag, "AGENT_READ_TOKEN", "correct-token")
    with pytest.raises(HTTPException) as exc:
        diag._require_agent_token("wrong")
    assert exc.value.status_code == 401
    paths = {r.path for r in diag.router.routes}
    assert "/diag/agent/trade-decisions" in paths
