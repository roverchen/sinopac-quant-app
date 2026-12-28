import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("JWT_SECRET", "test-only-secret-at-least-32-chars-long")

import pytest
from fastapi import HTTPException

from api.routes import diag
from api.services.strategy_accounts import MARKET_PARAMS, STRATEGY_ACCOUNTS


def test_agent_token_fails_closed_when_unset(monkeypatch):
    monkeypatch.setattr(diag, "AGENT_READ_TOKEN", "")
    with pytest.raises(HTTPException) as exc:
        diag._require_agent_token("anything")
    assert exc.value.status_code == 401


def test_agent_token_wrong_and_missing(monkeypatch):
    monkeypatch.setattr(diag, "AGENT_READ_TOKEN", "correct-token")
    for bad in ("", "wrong-token"):
        with pytest.raises(HTTPException) as exc:
            diag._require_agent_token(bad)
        assert exc.value.status_code == 401


def test_agent_token_accepts_correct(monkeypatch):
    monkeypatch.setattr(diag, "AGENT_READ_TOKEN", "correct-token")
    diag._require_agent_token("correct-token")  # no raise


def test_resolve_accounts():
    assert diag._resolve_accounts("all") == ["system_auto", "system_eric"]
    assert diag._resolve_accounts("system_eric") == ["system_eric"]
    with pytest.raises(HTTPException) as exc:
        diag._resolve_accounts("some_user")
    assert exc.value.status_code == 400


def test_params_shape():
    for market in ("TW", "US", "CRYPTO"):
        p = MARKET_PARAMS[market]
        for key in ("tp_pct", "sl_pct", "min_score", "regime_filter"):
            assert key in p
    assert MARKET_PARAMS["CRYPTO"]["min_score"] == 75.0
    assert STRATEGY_ACCOUNTS["system_auto"]["markets"] == ["US", "CRYPTO"]
    assert STRATEGY_ACCOUNTS["system_eric"]["markets"] == ["TW"]


def test_agent_routes_are_read_only():
    agent_paths = [r.path for r in diag.router.routes if "agent" in r.path]
    assert agent_paths  # endpoints exist
    for route in diag.router.routes:
        if "agent" in route.path:
            assert route.methods <= {"GET", "HEAD"}, route.path
