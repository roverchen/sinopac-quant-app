import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from api.services.strategy_accounts import passes_entry_gates

def test_min_score_all_markets():
    for m in ("TW", "US"):
        assert passes_entry_gates(64.9, m, {"above_ma200": True})[0] is False
        assert passes_entry_gates(65.0, m, {"above_ma200": True})[0] is True
    # CRYPTO min_score raised to 75 on 2026-12-29 (backtest)
    assert passes_entry_gates(74.9, "CRYPTO", None)[0] is False
    assert passes_entry_gates(75.0, "CRYPTO", None)[0] is True

def test_tw_regime_filter():
    assert passes_entry_gates(80, "TW", {"above_ma200": False})[0] is False
    assert passes_entry_gates(80, "TW", {"above_ma200": True})[0] is True

def test_regime_only_tw():
    assert passes_entry_gates(80, "US", {"above_ma200": False})[0] is True
    assert passes_entry_gates(80, "CRYPTO", {"above_ma200": False})[0] is True

def test_missing_regime_allows_with_warning():
    ok, reason = passes_entry_gates(80, "TW", None)
    assert ok is True and "unavailable" in reason
