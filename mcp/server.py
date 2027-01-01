"""Read-only MCP server for quant-pro (sinopac-quant-app).

Wraps the read-only agent API (X-Agent-Token). No trading, trigger or
config-mutation tools exist here, by design.

Env:
  QUANT_PRO_BASE_URL  e.g. https://quant-pro-666086971776.asia-east1.run.app
  AGENT_READ_TOKEN    read-only token (never commit it)
"""
import os

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("quant-pro")

BASE_URL = os.environ.get("QUANT_PRO_BASE_URL", "").rstrip("/")
TOKEN = os.environ.get("AGENT_READ_TOKEN", "")
TIMEOUT = 30.0


def _get(path: str, params: dict | None = None) -> dict:
    if not BASE_URL:
        raise RuntimeError("QUANT_PRO_BASE_URL env var is not set")
    if not TOKEN:
        raise RuntimeError("AGENT_READ_TOKEN env var is not set")
    try:
        resp = httpx.get(
            f"{BASE_URL}{path}",
            params=params or {},
            headers={"X-Agent-Token": TOKEN},
            timeout=TIMEOUT,
        )
    except httpx.HTTPError as exc:
        raise RuntimeError(f"quant-pro request failed: {exc}") from exc
    if resp.status_code == 401:
        raise RuntimeError("unauthorized: check AGENT_READ_TOKEN")
    if resp.status_code >= 400:
        raise RuntimeError(f"quant-pro returned HTTP {resp.status_code}: {resp.text[:200]}")
    return resp.json()


@mcp.tool()
def get_agent_report(top: int = 5) -> dict:
    """Full read-only report: top candidates, entry-gate verdicts, regime,
    robot status and strategy positions for TW/US/CRYPTO."""
    return _get("/api/diag/agent-report", {"top": max(1, min(top, 20))})


@mcp.tool()
def get_positions(account: str = "all") -> dict:
    """Open positions for system_auto, system_eric, or all."""
    return _get("/api/diag/agent/positions", {"account": account})


@mcp.tool()
def get_trades(account: str = "all", limit: int = 50) -> dict:
    """Recent trade-log entries (limit clamped to 1-200)."""
    return _get("/api/diag/agent/trades",
                {"account": account, "limit": max(1, min(limit, 200))})


@mcp.tool()
def get_strategy_params() -> dict:
    """Per-market TP/SL/min_score/regime params and strategy account markets."""
    return _get("/api/diag/agent/params")


@mcp.tool()
def get_market(market: str, top: int = 5) -> dict:
    """One market (TW, US or CRYPTO): pool timestamp, regime, gate, top candidates."""
    return _get(f"/api/diag/agent/market/{market.strip().upper()}",
                {"top": max(1, min(top, 20))})


@mcp.tool()
def get_scan_status() -> dict:
    """Per-market scan diagnostics: last attempt/success/error, duration,
    pool timestamp/age, partial flag, regime presence."""
    return _get("/api/diag/agent/scan-status")


@mcp.tool()
def get_trade_decisions(limit: int = 5) -> dict:
    """Per-market recent trade decisions: candidate symbol/score, gate
    verdict, skip reason or order result, trigger and timestamp."""
    return _get("/api/diag/agent/trade-decisions",
                {"limit": max(1, min(limit, 20))})


if __name__ == "__main__":
    mcp.run()  # stdio transport
