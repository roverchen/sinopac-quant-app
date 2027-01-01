from fastapi import APIRouter, Depends, Header, HTTPException
import hmac
import logging
import os
from typing import List, Dict
from datetime import datetime
from api.routes.auth import get_current_user, require_admin
from api.config import WAKEUP_TOKEN, AGENT_READ_TOKEN

router = APIRouter(prefix="/diag", tags=["diagnostics"])

# Global log buffer
MAX_LOGS = 50
log_buffer: List[Dict] = []

class DiagnosticHandler(logging.Handler):
    def emit(self, record):
        try:
            log_entry = {
                "timestamp": datetime.fromtimestamp(record.created).strftime("%H:%M:%S"),
                "level": record.levelname,
                "message": record.getMessage(),
                "module": record.module
            }
            log_buffer.insert(0, log_entry)
            if len(log_buffer) > MAX_LOGS:
                log_buffer.pop()
        except Exception:
            pass

# Register log handler
root_logger = logging.getLogger()
handler = DiagnosticHandler()
handler.setLevel(logging.WARNING) 
root_logger.addHandler(handler)

@router.get("/logs")
async def get_logs(current_user: str = Depends(require_admin)):
    from api.services.shioaji_service import shioaji_service
    acc_info = shioaji_service.get_account_info(current_user)
    
    return {
        "logs": log_buffer,
        "system_info": {
            "version": "v2.7.7",
            "environment": "production",
            "status": "healthy" if not any(l["level"] == "ERROR" for l in log_buffer) else "warning",
            "shioaji_status": acc_info.get("status", "disconnected") if acc_info else "disconnected"
        }
    }

@router.post("/clear")
async def clear_logs(current_user: str = Depends(require_admin)):
    log_buffer.clear()
    return {"status": "success"}

@router.post("/trigger_auto_trade")
async def trigger_auto_trade(market: str = "TW", strategy_user_id: str = "system_auto", current_user: str = Depends(require_admin)):
    """Manually trigger the AutoRobot cycle for testing"""
    from api.services.auto_trade_service import robot
    import threading
    
    # Run in background to not block API
    threading.Thread(target=robot.perform_daily_trade, kwargs={"market_type": market, "strategy_user_id": strategy_user_id, "trigger": "manual"}, daemon=True).start()
    
    return {
        "status": "triggered",
        "market": market,
        "strategy_user_id": strategy_user_id,
        "message": f"Auto-trade cycle initiated for {strategy_user_id} on {market}. Check Trade History or Diag Logs for updates."
    }

@router.get("/wakeup")
async def wakeup(x_wakeup_token: str = Header(default="")):
    """Daily scheduler wakeup endpoint.
    Runs the consolidated makeup logic once so the service can catch up all
    due strategy/market tasks before Cloud Run scales back down.
    """
    # Fail closed: without WAKEUP_TOKEN configured the endpoint is
    # closed, because it can trigger scans and makeup trades. Prefer
    # the X-Wakeup-Token header only. Query-string tokens land in access
    # logs and leaked twice (2026-12-28), so they are no longer accepted.
    supplied = x_wakeup_token  # header only: query tokens leak into access logs
    if not WAKEUP_TOKEN or not hmac.compare_digest(supplied, WAKEUP_TOKEN):
        raise HTTPException(status_code=401, detail="unauthorized")

    from api.services.auto_trade_service import robot
    print(f"[Diag] Wakeup pulse received @ {datetime.now()}")
    
    # [v2.7.5] Run the logic in a separate thread to avoid "RuntimeError: asyncio.run() from running loop"
    import threading
    worker = threading.Thread(target=lambda: robot.ensure_fresh_scans(trigger="wakeup"))
    worker.start()
    worker.join() # Await completion to keep Cloud Run alive
    
    return {
        "status": "success",
        "timestamp": datetime.now().isoformat(),
        "message": "System wake-up successful. All scheduled tasks and makeup trades processed."
    }


# --- Read-only agent API -------------------------------------------------
# Auth: X-Agent-Token header vs AGENT_READ_TOKEN, constant-time compare,
# fail closed when unset. Read-only by construction: these handlers only
# read scan pools, trade logs and static strategy params. There is no
# order/trigger/config-mutation endpoint for agents, by design.

AGENT_ACCOUNTS = ("system_auto", "system_eric")
AGENT_MARKETS = ("TW", "US", "CRYPTO")


def _require_agent_token(x_agent_token: str) -> None:
    if not AGENT_READ_TOKEN or not hmac.compare_digest(x_agent_token or "", AGENT_READ_TOKEN):
        raise HTTPException(status_code=401, detail="unauthorized")


def _field(r, k, default=None):
    return r.get(k, default) if isinstance(r, dict) else getattr(r, k, default)


def _market_view(market: str, top: int) -> dict:
    from api.services.quant_service import get_cached_pool
    from api.services.strategy_accounts import passes_entry_gates, get_market_params

    pool = get_cached_pool(market) or {}
    results = pool.get("results", []) or []
    ranked = sorted(results, key=lambda r: _field(r, "score", 0) or 0, reverse=True)
    candidates = [{
        "symbol": _field(r, "symbol"), "name": _field(r, "name"),
        "score": _field(r, "score"), "value_score": _field(r, "value_score"),
        "pullback_score": _field(r, "pullback_score"), "rs_score": _field(r, "rs_score"),
        "price": _field(r, "price"), "level": _field(r, "level"),
        "ma20_diff": _field(r, "ma20_diff"), "macd_status": _field(r, "macd_status"),
        "suggestion": _field(r, "suggestion"),
    } for r in ranked[:top]]
    gate = None
    if ranked:
        ok, reason = passes_entry_gates(_field(ranked[0], "score"), market, regime=pool.get("regime"))
        gate = {"top_symbol": _field(ranked[0], "symbol"), "ok": ok, "reason": reason}
    return {
        "pool_timestamp": pool.get("timestamp"),
        "regime": pool.get("regime"),
        "min_score": get_market_params(market).get("min_score"),
        "gate": gate,
        "top_candidates": candidates,
    }


def _positions(uid: str) -> list:
    from api.services.storage_service import get_user_trade_logs
    try:
        logs = get_user_trade_logs(uid) or []
    except Exception:
        return []
    keys = ("symbol", "name", "qty", "buy_price", "price", "current_price",
            "pnl", "pnl_percent", "market", "date", "timestamp", "status")
    return [{k: L.get(k) for k in keys if k in L}
            for L in logs if isinstance(L, dict) and L.get("entry_type") == "POSITION"]


def _resolve_accounts(account: str) -> list:
    account = (account or "all").strip().lower()
    if account == "all":
        return list(AGENT_ACCOUNTS)
    if account in AGENT_ACCOUNTS:
        return [account]
    raise HTTPException(status_code=400, detail="account must be system_auto, system_eric or all")


def _scan_status_view(status_by_market: dict, pools: dict, now=None) -> dict:
    now = now or datetime.now()
    view = {}
    for market in AGENT_MARKETS:
        pool = pools.get(market) or {}
        ts = pool.get("timestamp")
        age_hours = None
        if ts:
            try:
                pool_ts = datetime.fromisoformat(str(ts).replace("Z", "+00:00")).replace(tzinfo=None)
                age_hours = round((now - pool_ts).total_seconds() / 3600, 2)
            except Exception:
                age_hours = None
        record = (status_by_market or {}).get(market) or {}
        view[market] = {
            "status": record.get("status"),
            "trigger": record.get("trigger"),
            "last_attempt_at": record.get("last_attempt_at"),
            "last_success_at": record.get("last_success_at"),
            "duration_seconds": record.get("duration_seconds"),
            "result_count": record.get("result_count"),
            "error_type": record.get("error_type"),
            "error_message": record.get("error_message"),
            "pool_timestamp": ts,
            "pool_age_hours": age_hours,
            "pool_is_partial": bool(pool.get("is_partial")),
            "regime_present": pool.get("regime") is not None,
        }
    return view


def _collect_scan_status() -> dict:
    from api.services.quant_service import get_cached_pool
    from api.services.storage_service import get_scan_status
    try:
        stored = get_scan_status()
    except Exception:
        stored = {}
    pools = {}
    for market in AGENT_MARKETS:
        try:
            pools[market] = get_cached_pool(market) or {}
        except Exception:
            pools[market] = {}
    return _scan_status_view(stored, pools)


@router.get("/agent/scan-status")
async def agent_scan_status(x_agent_token: str = Header(default="")):
    """Per-market scan diagnostics: last attempt/success/error, pool age."""
    _require_agent_token(x_agent_token)
    return {"generated_at": datetime.now().isoformat(),
            "scan_status": _collect_scan_status()}



def _collect_trade_decisions(limit: int = 5) -> dict:
    from api.services.storage_service import get_trade_decisions
    try:
        stored = get_trade_decisions() or {}
    except Exception:
        stored = {}
    return {m: list(stored.get(m, []))[:limit] for m in AGENT_MARKETS}


@router.get("/agent/trade-decisions")
async def agent_trade_decisions(limit: int = 5, x_agent_token: str = Header(default="")):
    """Per-market recent trade decisions: candidate, gate, skip/order."""
    _require_agent_token(x_agent_token)
    limit = max(1, min(limit, 20))
    return {"generated_at": datetime.now().isoformat(),
            "trade_decisions": _collect_trade_decisions(limit)}


@router.get("/agent-report")
async def agent_report(top: int = 5, x_agent_token: str = Header(default="")):
    """Read-only report for the owner's agent: top candidates per market,
    entry-gate verdicts, regime, robot status, strategy positions."""
    _require_agent_token(x_agent_token)
    top = max(1, min(top, 20))
    from api.services.storage_service import get_robot_status
    return {"generated_at": datetime.now().isoformat(),
            "robot_status": get_robot_status(),
            "markets": {m: _market_view(m, top) for m in AGENT_MARKETS},
            "scan_status": _collect_scan_status(),
            "trade_decisions": _collect_trade_decisions(1),
            "positions": {uid: _positions(uid) for uid in AGENT_ACCOUNTS}}


@router.get("/agent/positions")
async def agent_positions(account: str = "all", x_agent_token: str = Header(default="")):
    _require_agent_token(x_agent_token)
    return {"generated_at": datetime.now().isoformat(),
            "positions": {uid: _positions(uid) for uid in _resolve_accounts(account)}}


@router.get("/agent/trades")
async def agent_trades(account: str = "all", limit: int = 50,
                       x_agent_token: str = Header(default="")):
    _require_agent_token(x_agent_token)
    limit = max(1, min(limit, 200))
    from api.services.storage_service import get_user_trade_logs
    # Whitelist fields: trade logs must never leak credentials/settings.
    keys = ("trade_id", "entry_type", "status", "symbol", "name", "market",
            "action", "side", "qty", "price", "buy_price", "sell_price",
            "pnl", "pnl_percent", "date", "timestamp", "score", "reason")
    trades = {}
    for uid in _resolve_accounts(account):
        try:
            logs = get_user_trade_logs(uid) or []
        except Exception:
            logs = []
        entries = [{k: L.get(k) for k in keys if k in L}
                   for L in logs if isinstance(L, dict)]
        entries.sort(key=lambda e: str(e.get("timestamp") or e.get("date") or ""), reverse=True)
        trades[uid] = entries[:limit]
    return {"generated_at": datetime.now().isoformat(), "trades": trades}


@router.get("/agent/params")
async def agent_params(x_agent_token: str = Header(default="")):
    _require_agent_token(x_agent_token)
    from api.services.strategy_accounts import MARKET_PARAMS, STRATEGY_ACCOUNTS
    return {
        "market_params": MARKET_PARAMS,
        "strategy_accounts": {
            uid: {"strategy_key": cfg.get("strategy_key"), "label": cfg.get("label"),
                  "markets": cfg.get("markets", [])}
            for uid, cfg in STRATEGY_ACCOUNTS.items()
        },
    }


@router.get("/agent/market/{market}")
async def agent_market(market: str, top: int = 5,
                       x_agent_token: str = Header(default="")):
    _require_agent_token(x_agent_token)
    market = market.strip().upper()
    if market not in AGENT_MARKETS:
        raise HTTPException(status_code=400, detail="market must be TW, US or CRYPTO")
    top = max(1, min(top, 20))
    return {"generated_at": datetime.now().isoformat(), "market": market,
            **_market_view(market, top)}
