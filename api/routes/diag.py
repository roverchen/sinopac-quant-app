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
    threading.Thread(target=robot.perform_daily_trade, kwargs={"market_type": market, "strategy_user_id": strategy_user_id}, daemon=True).start()
    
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
    worker = threading.Thread(target=robot.ensure_fresh_scans)
    worker.start()
    worker.join() # Await completion to keep Cloud Run alive
    
    return {
        "status": "success",
        "timestamp": datetime.now().isoformat(),
        "message": "System wake-up successful. All scheduled tasks and makeup trades processed."
    }


@router.get("/agent-report")
async def agent_report(top: int = 5, x_agent_token: str = Header(default="")):
    """Read-only report for the owner's agent: top candidates per market,
    entry-gate verdicts, regime, robot status, strategy positions.
    Auth: X-Agent-Token header vs AGENT_READ_TOKEN (fail closed)."""
    if not AGENT_READ_TOKEN or not hmac.compare_digest(x_agent_token, AGENT_READ_TOKEN):
        raise HTTPException(status_code=401, detail="unauthorized")
    top = max(1, min(top, 20))
    from api.services.quant_service import get_cached_pool
    from api.services.strategy_accounts import passes_entry_gates, get_market_params
    from api.services.storage_service import get_robot_status, get_user_trade_logs

    markets = {}
    for market in ("TW", "US", "CRYPTO"):
        pool = get_cached_pool(market) or {}
        results = pool.get("results", []) or []
        def field(r, k, default=None):
            return r.get(k, default) if isinstance(r, dict) else getattr(r, k, default)
        ranked = sorted(results, key=lambda r: field(r, "score", 0) or 0, reverse=True)
        candidates = []
        for r in ranked[:top]:
            candidates.append({
                "symbol": field(r, "symbol"), "name": field(r, "name"),
                "score": field(r, "score"), "value_score": field(r, "value_score"),
                "pullback_score": field(r, "pullback_score"), "rs_score": field(r, "rs_score"),
                "price": field(r, "price"), "level": field(r, "level"),
                "ma20_diff": field(r, "ma20_diff"), "macd_status": field(r, "macd_status"),
                "suggestion": field(r, "suggestion"),
            })
        gate = None
        if ranked:
            ok, reason = passes_entry_gates(field(ranked[0], "score"), market, regime=pool.get("regime"))
            gate = {"top_symbol": field(ranked[0], "symbol"), "ok": ok, "reason": reason}
        markets[market] = {
            "pool_timestamp": pool.get("timestamp"),
            "regime": pool.get("regime"),
            "min_score": get_market_params(market).get("min_score"),
            "gate": gate,
            "top_candidates": candidates,
        }

    positions = {}
    for uid in ("system_auto", "system_eric"):
        try:
            logs = get_user_trade_logs(uid) or []
            positions[uid] = [
                {k: L.get(k) for k in ("symbol", "name", "qty", "buy_price", "price", "market", "date", "timestamp")}
                for L in logs if isinstance(L, dict) and L.get("entry_type") == "POSITION"
            ]
        except Exception:
            positions[uid] = []

    return {"generated_at": datetime.now().isoformat(),
            "robot_status": get_robot_status(),
            "markets": markets, "positions": positions}
