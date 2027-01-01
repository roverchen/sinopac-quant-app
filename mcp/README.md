# quant-pro MCP server (read-only)

Exposes the quant-pro read-only agent API as MCP tools for AI agents
(Claude Code or any MCP client). **Read-only by design**: no order,
trigger, or config-mutation tools exist. The token cannot trade, change
settings, or read credentials.

## Tools

| Tool | Description |
|---|---|
| `get_agent_report(top=5)` | Top candidates, gate verdicts, regime, robot status, positions (TW/US/CRYPTO) |
| `get_positions(account="all")` | Open positions (`system_auto` / `system_eric` / `all`) |
| `get_trades(account="all", limit=50)` | Recent trade-log entries (limit 1-200) |
| `get_strategy_params()` | Per-market TP/SL/min_score/regime + strategy account markets |
| `get_market(market, top=5)` | One market: pool timestamp, regime, gate, top candidates |
| `get_scan_status()` | Per-market last scan attempt/success/error, pool age, regime presence |
| `get_trade_decisions(limit=5)` | Per-market recent trade decisions: candidate, gate, skip reason or order result |

## Setup

```bash
pip install -r mcp/requirements.txt
export QUANT_PRO_BASE_URL="https://quant-pro-666086971776.asia-east1.run.app"
export AGENT_READ_TOKEN="<read-only token>"   # never commit this
python3 mcp/server.py   # stdio transport
```

## Claude Code

```bash
claude mcp add quant-pro \
  -e QUANT_PRO_BASE_URL=https://quant-pro-666086971776.asia-east1.run.app \
  -e AGENT_READ_TOKEN=<read-only token> \
  -- python3 /path/to/sinopac-quant-app/mcp/server.py
```

## Generic MCP client (JSON config)

```json
{
  "mcpServers": {
    "quant-pro": {
      "command": "python3",
      "args": ["/path/to/sinopac-quant-app/mcp/server.py"],
      "env": {
        "QUANT_PRO_BASE_URL": "https://quant-pro-666086971776.asia-east1.run.app",
        "AGENT_READ_TOKEN": "<read-only token>"
      }
    }
  }
}
```

The token is read from the environment only and is never logged.
Rotate it by updating `AGENT_READ_TOKEN` on Cloud Run and in the client.
