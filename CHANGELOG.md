# Changelog

## Version 2.2 Series

### v2.8.9 (2027-01-01)
- **US currency bug + trade-decision diagnostics**: prod 2026-12-31 US gate passed (DOW 73.9 >= 65) but no order placed.
  - [Fix] Pool US entry_price is USD while get_current_price returns TWD; divergence check compared TWD vs USD (~3100% > 3%), skipping every US buy when live price fetch succeeded. Prices now unified via `resolve_trade_prices()` with explicit currency: same-currency divergence, qty from TWD budget / TWD price (was inflated ~32x), native order price USD for US (was divided by rate twice). TW/CRYPTO paths unchanged; mirror buys swept.
  - [Backend] Persistent per-market trade decisions (Firestore `users/system_auto.trade_decisions`, cap 20/market, in-memory fallback, field whitelist): candidate symbol/score, gate verdict, skip reason or order result, trigger, timestamp.
  - [Backend] `GET /api/diag/agent/trade-decisions` (read-only agent token), latest decision per market in agent-report; MCP tool `get_trade_decisions`.
  - [Tests] `tests/test_trade_currency.py` (US divergence/qty/order price, TW/CRYPTO unchanged, decision recording, endpoint auth).

### v2.8.8 (2026-12-31)
- **Scan diagnostics + stale-pool root-cause fixes**: prod 2026-12-30 wakeup refreshed US but TW/CRYPTO pools stayed >2 days old, regime null.
  - [Fix] Market order in `ensure_fresh_scans` is now CRYPTO -> US -> TW, so the long TW full scan (1351 symbols) cannot starve small markets behind it; `cloudbuild.yaml` deploy adds `--timeout 1800` (Cloud Run default 300s could kill the wakeup request mid-TW-scan).
  - [Fix] `run_market_scan` no longer swallows failures silently: it returns an outcome dict, empty-result scans are errors, regime is computed before the chunk loop so partial pools carry it, and `pool_needs_scan` treats partial pools as needing a scan (a fresh-timestamp partial pool previously masked failed scans for 20h).
  - [Fix] If a market pool is still stale after the scan attempt, makeup trades for that market are skipped with a loud Degraded status instead of trading on stale inputs; other markets continue.
  - [Backend] Persistent per-market scan status (Firestore `users/system_auto.scan_status`, in-memory fallback): last attempt/success, duration, result count, error type/message, trigger source (wakeup/startup/manual/makeup).
  - [Backend] `GET /api/diag/agent/scan-status` (read-only agent token) and additive `scan_status` in agent-report; MCP tool `get_scan_status`.
  - [Tests] `tests/test_scan_status.py`.

### v2.8.7 (2026-12-30)
- [Fix] Wakeup scans stale pools before makeup trades: pool-age threshold 24h -> 20h via pure `pool_needs_scan()`. Prod 2026-12-29: previous night's pool was 23h51m old at 23:20 wakeup, old >24h check skipped the scan, trades used day-old candidates and regime stayed null. Scan failure logs and continues with existing pool. Tests: `tests/test_pool_freshness.py`.

### v2.8.6 (2026-12-29)
- **Read-only agent API expansion + MCP server**:
  - [Backend] New agent endpoints (all `X-Agent-Token`, fail-closed, strictly read-only): `GET /api/diag/agent/positions`, `/agent/trades` (limit 1-200, field-whitelisted), `/agent/params`, `/agent/market/{market}`; existing `/agent-report` unchanged. No order/trigger/config-mutation surface for agents.
  - [MCP] `mcp/server.py` (FastMCP, stdio): tools `get_agent_report`, `get_positions`, `get_trades`, `get_strategy_params`, `get_market`; reads `QUANT_PRO_BASE_URL`/`AGENT_READ_TOKEN` from env, never logs token. Setup in `mcp/README.md`.
  - [Fix] `strategy_accounts.py` syntax error from PR #12 (inline comment swallowed the CRYPTO dict closing) and duplicate `system_eric` key removed; deploys since PR #12 may have failed startup, leaving the previous revision serving.
  - [Tests] `tests/test_agent_api.py` (auth fail-closed, account resolution, params shape, read-only routes); stale CRYPTO threshold in entry-gate test updated to 75.

### v2.8.5 (2026-12-29)
- **Strategy configuration from Eric/exit-grid backtests** (2y, costs included):
  - [Backend] Rover TW entries disabled (PR #11): `system_auto` markets US+CRYPTO only; TW entries are Eric-only. Existing Rover TW positions remain exit-monitored. Eric (gate+regime) expectancy +4.47%/trade PF 2.36 DD -1.0% vs Rover TW +2.57%; original Eric without gates was -0.22%.
  - [Backend] CRYPTO min_score 65 -> 75 (PR #12): expectancy +0.82% PF 1.12 at 65 vs +4.35% PF 1.72 win 39.8% at 75 (~1 trade/week).
  - [Backend] Exit params (PR #13): TW TP +20 -> +25 (exp +4.47 -> +5.50%); US SL -7 -> -10 (exp +5.65 -> +8.17%, win 45.3 -> 58.5%, DD -3.6 -> -5.9%); CRYPTO unchanged +30/-10. Time stop and partial profit tested and rejected (lower expectancy in all markets).
  - Final config: TW Eric gate65+MA200 TP+25/SL-5; US Rover gate65 TP+25/SL-10; CRYPTO Rover gate75 TP+30/SL-10 half size.

### v2.8.4 (2026-12-28/29)
- **Security/ops**:
  - [Backend] Wakeup token is header-only (`X-Wakeup-Token`); query-string tokens removed after leaking into access logs twice. Scheduler updated accordingly, token rotated.
  - [Backend] Read-only agent report API `GET /api/diag/agent-report` (`X-Agent-Token` / `AGENT_READ_TOKEN`, fail-closed): top candidates, entry-gate verdicts, regime, robot status, strategy positions.
  - [Backend] Regime persistence fix: scan regime is stored in the Firestore scan doc and restored on pool load, so the TW MA200 gate no longer degrades to allow-all after instance restarts.
  - [Deploy] `cloudbuild.yaml` pins `--max-instances=1`. Production auto-deploys via the existing Cloud Build trigger `deploy-quant-pro` on every push to main (project financial-products-489807); manual `gcloud builds submit` is fallback only.
  - [Docs] README/strategy docs synced with production setup, env vars, entry gates and known issues.

### v2.8.3 (2026-12-28)
- **Strategy: entry gates from backtest** (2y, costs included):
  - [Backend] Minimum score 65 in all markets; below-threshold days do not trade. Backtest expectancy/trade: TW +0.30%->+1.50%, US +4.40%->+5.65%, CRYPTO -0.23%->+0.74%.
  - [Backend] TW-only regime filter: no TW entries while ^TWII is below MA200 (combined TW expectancy +2.57%, drawdown halved in backtest; filter hurt US/CRYPTO so not applied there).
  - [Backend] Eric strategy no longer falls back to buying the top TW pick when filters match nothing.
  - [Backend] Stablecoins excluded from the crypto candidate pool.
  - [Backend] Market scan stores index regime (close vs MA200) in the data pool.

### v2.8.2 (2026-12-28)
- **Reliability: P1 trading fixes**:
  - [Backend] Exit checks use a non-blocking re-entry lock; overlapping runs are skipped to prevent duplicate sells.
  - [Backend] Daily trade lock is released when a run ends without placing a trade (makeup can retry same day); lock errors now skip the trade instead of allowing duplicate execution.
  - [Backend] Exit/mirror order results are checked; failures no longer send success notifications.
  - [Backend] Shioaji mock clients are no longer cached; credential updates invalidate the cached client. CA certificate temp file is randomized and deleted after activation.
  - [Backend] Manual orders validate qty/price > 0, action Buy/Sell only, and buy amount cap from `max_order_limit`.
  - [Backend] Unified USD/TWD fallback via `USD_TWD_FALLBACK` env (default 32.0).

### v2.8.1 (2026-12-28)
- **Security: P0 hardening**:
  - [Backend] Google login allowlist via `ALLOWED_EMAILS` (fail-closed, rechecked per request); admin-only auto-trade trigger and diagnostics via `ADMIN_EMAILS`.
  - [Backend] Fixed IDOR: trade `user_id` limited to self or read-only system strategy accounts; cancelling system orders is admin-only.
  - [Backend] Removed hardcoded JWT secret fallback; `JWT_SECRET` env (>=32 chars) is required or the service refuses to start.
  - [Backend] `/auth/me` returns masked credentials; settings saves preserve stored secrets; optional Fernet encryption at rest via `CREDENTIALS_ENCRYPTION_KEY`.
  - [Backend] Auth required for quant scan/results/history/trend; `/diag/wakeup` fail-closed without `WAKEUP_TOKEN` (header supported); CORS allowlist; no tracebacks to clients.
  - [Repo] History rewritten to remove cache/ CSVs, shared_results pickles and web/node_modules (.git 369 MB -> 1.6 MB); all clones must re-clone.

### v2.8.0 (2026-07-31)
- **Fix: Stop-Loss Slippage & Catastrophic Losses**:
  - [Backend] Reduced exit checks from every 5 minutes to every 1 minute in `AutoRobot`, cutting price slippage on fast-dropping positions (realized losses previously ran -5.4% to -9.6% vs the -5% SL).
  - [Backend] Fixed the >90% data-sanity guard: it only skips exits for NON-crypto positions (currency-mismatch data bug). CRYPTO crashes (e.g. `alicetwd` -96.8%) now trigger a stop-loss instead of being permanently held.
  - [Backend] Added a `-50%` hard stop so no position can ever stay open past a catastrophic loss (`_check_user_exits` → `_execute_exit`).
  - [Backend] Extracted shared `_execute_exit()` helper for TP/SL/hard-stop sells to remove duplicated sell/notification logic.
- **Separated Per-Market Risk Parameters**:
  - [Backend] New `MARKET_PARAMS` in `strategy_accounts.py` gives each market independent TP/SL/position sizing:
    - TW: TP 20% / SL -5% / 1.0x (lowest win rate, strict SL to cap slippage)
    - US: TP 25% / SL -7% / 1.0x (strongest performer, wider SL, let winners run)
    - CRYPTO: TP 30% / SL -10% / 0.5x (crash-prone, half-size positions, hard stop caps tail risk)
  - [Backend] `perform_daily_trade` and `_execute_mirror_buys` apply the per-market `sip_multiplier` (CRYPTO positions are half size).
  - [Backend] `check_exits` for strategy accounts now resolves TP/SL per position market; followers keep their personal `tp_pct`/`sl_pct` settings.
- [Maintenance] Bumped backend version to `v2.8.0` and synced documentation.

### v2.7.9 (2026-06-13)
- **Fix: Automated Trading Currency Alignment**:
  - [Backend] Refactored `perform_daily_trade`, `_execute_mirror_buys`, and `_check_user_exits` in `auto_trade_service.py` to calculate order volume in TWD but submit orders using native currencies.
  - [Backend] Modified `MatchingEngine._check_pending_orders` to check and compare limit prices in their native currencies, preventing incorrect matching.
  - [Backend] Unified order placing currency flow: always submit using native currencies (USD for US/USD-crypto, TWD for TW/TWD-crypto).
  - [Maintenance] Executed `scratch/fix_june_trades.py` data recovery script to fix double-converted stablecoin positions and historical sell realized PnL logs from June 12th and 13th.

### v2.7.8 (2026-06-11)
- **Fix: Currency Double-Conversion for Crypto**:
  - [Backend] Introduced `is_usd_denominated(symbol, market)` helper to differentiate TWD and USD crypto assets.
  - [Backend] Normalized `get_current_price` to consistently return TWD for all assets.
  - [Backend] Updated matching engine and trades summary routes to correctly compute TWD prices.
  - [Maintenance] Cleaned up historical double-converted stablecoin buy prices.

### v2.7.7 (2026-05-17)
- [Maintenance] Bumped backend version to `v2.7.7`.
- [Maintenance] Synchronized `README.md`, diagnostic metadata, and release notes with the current runtime version.
- [Maintenance] Updated documentation to reflect Python 3.9 compatibility.

### v2.7.6 (2026-05-03)
- **Scheduler Optimization & Robustness**:
  - [Backend] Offloaded `AutoRobot` scheduled tasks (`ensure_fresh_scans`, `check_exits`) to dedicated threads to prevent market scanning from blocking the main scheduler loop.
  - [Backend] Implemented `_is_scanning` state lock in `AutoRobot` to prevent redundant concurrent scans.
  - [Backend] Optimized `ensure_fresh_scans` with proper try-except-finally blocks for status consistency.
  - [Maintenance] Forced-reset robot status to "Idle" to unblock systems stuck in perpetual scanning.

### v2.7.5 (2026-04-28)
- **Cloud Run & Stability Optimization**:
+  - [Backend] Resolved `RuntimeError: asyncio.run() from running loop` by offloading `ensure_fresh_scans` to a dedicated thread in the `/diag/wakeup` endpoint.
+  - [Backend] Implemented `AutoRobot` self-healing: automatically resets the robot status to "Idle" if stuck in a processing state for more than 30 minutes.
+  - [API] Unified version reporting across all diagnostic and main endpoints.
+
+### v2.7.4 (2026-04-27)
- **Robust Full-Market Scanning (6,000+ Stocks)**:
+  - [Backend] Implemented persistent local backup lists in `api/data/` (JSON) to guarantee scanning breadth even during cloud network failures (SSL/404).
+  - [Backend] Expanded scanning scope to ~6,000 stocks: TW (Listed/OTC/Emerging/ETF), US (S&P500/NASDAQ), and MAX Crypto.
+  - [Backend] Increased partial save frequency from 500 to **100 stocks** to improve progress persistence in ephemeral environments.
+  - [Backend] Optimized symbol fetching with a "Cache-Scrape-Update" loop for self-healing backup lists.
+  - [Documentation] Updated `README.md` and `rules.md` to codify the new 6,000-stock target.

### v2.7.3 (2026-04-21)
- **Critical: Performance Restoration & Deep Recovery**:
  - [Maintenance] Recovered "The SMCI Disaster" (False -720k loss) by implementing an intelligent ROI heuristic in `recalc_pnl_hotfix.py`.
  - [Backend] Implemented `Unit Safety Guard` in `MatchingEngine` to force TWD normalization at the moment of fill execution.
  - [API] Refactored `get_performance_summary` to be unit-safe during runtime calculation of invested capital and PnL.
  - [Maintenance] Deep-cleaned all historical logs for `system_auto` to restore dashboard accuracy.

### v2.7.2 (2026-04-21)

### v2.7.1 (2026-04-20)

### v2.7.0 (2026-04-18)
- **UI Architecture Unification**:
  - [Frontend] Implemented `renderSymbolInfo` helper to standardize the "Ticker/Name/Time" column across all account tabs and views.
  - [Frontend] Unified column headers and information density across Current Positions, Pending Orders, and Trade History.
  - [Frontend] Added missing timestamps to the Positions view identifying column for perfect cross-page alignment.

### v2.6.9 (2026-04-18)
- **Fix: Trade History Name Display**:
  - [Backend] Implemented thread-safe global symbol-to-name caching and lazy fetching from external APIs (ISIN, Wikipedia, MAX).
  - [Backend] Added lazy name resolution to History and Pending Order endpoints to repair missing/generic names in existing logs.
  - [Backend] Guaranteed accurate name persistence during real-time fill execution in the `MatchingEngine`.

### v2.6.8 (2026-04-18)
- **Multi-Strategy Support**:
  - [Backend] Refactored `AutoRobot` and `MatchingEngine` to support multiple system accounts via `strategy_accounts.py`.
  - [Backend] Added filtering by `userId` for positions, history, and pending order endpoints.
  - [Backend] Enhanced `storage_service` and `trade_engine` for multi-account compatibility.
  - [Frontend] Updated `TradingControl` and `Dashboard` to support switching between different system strategy views.
  - [Maintenance] Synchronized `strategy-rover.md` with SIP mode and relative strength definitions.

### v2.6.7 (2026-04-13)
- **New Feature: SIP (Periodic Investment) Mode**:
  - [Backend] Replaced hardcoded quantities with a dynamic calculation based on `sip_amount_twd` (Default: 10,000 TWD).
  - [Backend] Enabled Odd-Lot (零股) trading for Taiwan market to match exact TWD amounts.
  - [Backend] Implemented currency-aware quantity calculation for US and Crypto markets.
  - [Maintenance] Added `sip_amount_twd` to global user settings.

### v2.6.6 (2026-04-13)
- **Critical Fix: Simulation PnL Accuracy**:
  - [Maintenance] Fixed `MatchingEngine` bug where US/Crypto prices were not converted to TWD during simulation fills due to `UnboundLocalError`.
  - [Maintenance] Corrected `system_auto` historical logs where ROI was incorrectly reported as -97%.
  - [Maintenance] Bumped version to `2.6.6`.

### v2.6.5 (2026-04-13)
- **Auto-Trade Recovery & Local Env Fixes**:
  - [Maintenance] Resolved stalled "Scanning" state by manually restarting sequences.
  - [Maintenance] Fixed local port conflict (8000 -> 8001).
  - [Maintenance] Updated `requirements.txt` for Python 3.9 compatibility and added `lxml`.
  - [Maintenance] Normalized `run_local.sh` to use virtual environment's Python.

### v2.6.4 (2026-04-10)
- **Architecture & Rules Synchronization**:
  - [Maintenance] Encapsulated legacy Streamlit files into a dedicated `streamlit/` subdirectory to decouple from modern FastAPI backend.
  - [Maintenance] Updated `rules.md` to correctly reflect Firestore as the distributed lock provider.
  - [Maintenance] Synchronized all backend version strings to `2.6.4`.

### v2.6.3 (2026-04-09)
- **Fix Critical Simulation Bug**:
  - [Maintenance] Fixed the -97% PnL bug where Crypto/US prices were compared directly against TWD positions without exchange rate conversion.
  - [Maintenance] Added `yfinance` TWD=X rate caching (10 min) to the `MatchingEngine`.
  - [Maintenance] Reset `system_auto` trade logs for a fresh, accurate performance start.

### v2.6.2 (2026-03-28)
- **Quant Engine Hotfix**:
  - [Backend] Fixed `UnboundLocalError` in `analyze_stock` caused by incorrect `sanitize` helper scope.
  - [Backend] Restored market scan functionality for all markets (TW, US, CRYPTO).

### v2.6.1 (2026-03-28)
- **Auto-Trade Recovery & Email Reversion**:
  - [Backend] Reverted default email sender to the owner address as requested.
  - [Backend] Fixed `AutoRobot` staleness bug: Added a 24-hour expiration check to `ensure_fresh_scans`.
  - [Backend] Prevented **Price Divergence Guard** from blocking trades due to 10-day-old stale scan data.

### v2.6.0 (2026-03-24)
- **Custom Email Service**:
  - [Backend] Updated `email_service.py` to support `info@vibe-coding.tw` as the default sender.
  - [Backend] Added SMTP configuration templates for professional email delivery.

### v2.5.3 (2026-03-23)
- **Rules Synchronization**:
  - [Maintenance] Updated `rules.md` to codify the new **Invested Capital ROI** and **Liquidity Filter** standards.
  - [Maintenance] Ensured `README.md` and `CHANGELOG.md` follow the updated versioning rules.

### v2.5.2 (2026-03-23)
- **Enhanced Safety Engine**:
  - [Backend] Increased exit-check frequency for robot from 30m to **5m**.
  - [Backend] Implemented **Liquidity Penalty** in `quant_service.py` to avoid low-volume "flash crash" risks (TW < 10M, Crypto < 1M turnover).
  - [Backend] Added **Price Divergence Guard** (3% limit) to prevent chasing sudden spikes.
  - [Backend] Enhanced audit logs by storing `buy_price` in `HISTORY` records.

### v2.5.1 (2026-03-23)
- **Dashboard UI Enhancements**:
  - [Frontend] Updated `Dashboard.jsx` to display **Invested Capital** and **Total PnL** under the system auto-trade return rate card.
  - [Frontend] Improved clarity of the performance summary by showing the scale of investments.

### v2.5.0 (2026-03-23)
- **Performance Tracking Overhaul**:
  - [Backend] Refactored `get_performance_summary` in `trade.py` to use **Actual Invested Capital** as the ROI denominator.
  - [Backend] Cumulative ROI now aggregates TW, US, and Crypto markets based on total purchase costs.
  - [Backend] Fixed "0% ROI" dilution by removing the hardcoded 1,000,000 simulation balance.

### v2.4.2 (2026-03-22)
- **Mobile Experience & Visual Feedback**:
  - [Frontend] Added **Lock Icons** and "Read-Only" indicators to `TradingControl.jsx` position rows for system accounts.
  - [Frontend] Improved mobile visibility of safety restrictions by ensuring "Locked" status is visible without hover.
  - [Frontend] Updated header subtitle to clearly state "Robot Managed" for system views.

### v2.4.1 (2026-03-22)
- **UI Safety Restrictions**:
  - [Frontend] Disabled manual "Sell" and "Cancel Order" buttons in `TradingControl.jsx` when viewing the **System Auto-Trade** account.
  - [Frontend] Added visual feedback ("系統自動標的不可手動賣出") to guide users.

### v2.4.0 (2026-03-22)
- **Simulation Lifecycle Optimization**:
  - [Backend] Implemented **Direct-Fill** for simulation trades: Bypass `PENDING` state and fill immediately.
  - [Backend] Automated **Legacy Order Flush**: Existing simulation `PENDING` orders are now automatically converted to `FILLED` status.
  - [Backend] Refactored `trade_engine.py` to expose public `execute_fill` method.

### v2.3.0 (2026-03-21)
- **Quant Engine v2.3 Major Momentum Update**:
  - [Backend] Implemented **Opening Strength (開盤強度)** indicator for gap detection.
  - [Backend] Introduced **Momentum Chase Mode** scoring boost for early high-strength gaps.
  - [Backend] Applied **Level-Check Filters**: 
    - Bonus for low-level (bottom) momentum gaps.
    - Penalty for high-level (exhaustion) momentum gaps.
  - [Backend] Optimized volatility filter to accept valid momentum gap spikes.
  - [Backend] Updated API schemas to include `opening_strength` and `rs_score`.

### v2.2.5 (2026-03-21)
- **Notification Enhancements**:
  - [Backend] Attempted to hide email address in `From` header to display only "Sinopac Quant Pro (no-reply)".

### v2.2.4 (2026-03-21)
- **Notification Enhancements**:
  - [Backend] Updated `email_service.py` to use a professional "no-reply" display name in the `From` header.

### v2.2.3 (2026-03-21)
- **UI Simplification**:
  - [Frontend] Removed "Trading Environment Control" header and Account Type tabs from `TradingControl.jsx`.
  - [Frontend] Default view is now always "Personal" unless deep-linked from Dashboard.

### v2.2.2 (2026-03-21)
- **Quant Engine Fixes**:
  - [Backend] Fixed `SyntaxError` and `IndentationError` in `quant_service.py` that caused startup crashes.
  - [Backend] Restored missing `fetch_batch_data` import in `run_market_scan`.
  - [Backend] Fixed `/quant/analyze` (Watchlist) to correctly fetch indices and exchange rates for RS/Currency calculation.
  - [Backend] Optimized local debugging for US and Crypto scans.

### v2.2.0 (2026-03-20) - **Quant Engine v2 Upgrade**
- **Enhanced Scoring Core**:
  - [Backend] Implemented **Relative Strength (RS)** comparison vs indices (^TWII, ^GSPC, BTC).
  - [Backend] Added **Volume Behavioral Detection**: Choking Volume (底部窒息量), Bottoming Volume (止跌量), and Washout Volume (縮量回測).
  - [Backend] Added **MACD Histogram Slope** to detect convergence/divergence earlier than crosses.
  - [Backend] Implemented **ATR-Volatility Filter** to penalize sudden volatility spikes (Fake breakouts).
  - [Backend] Added **Hard Stop-Loss Penalty** (Break MA20-3% or MACD negative flip).
  - [Backend] Updated scoring weights to 50/10/20/20 (Value) and 10/50/20/20 (Growth).

### v2.1.94 (2026-03-20)
- **UI Cleanup & Optimization**:
  - [Frontend] Relocated `sub_orders` (history of buys) from the "Current Positions" table to the "Sell Modal".
  - [Frontend] Improved Sell Modal layout with a scrollable history section for multiple buy entries.
  - [Frontend] Fixed JSX structural errors in `TradingControl.jsx`.

### v2.1.93 (2026-03-20)
- **Dashboard Performance Boost**:
  - [Backend] Added 1-hour in-memory cache for `/trend` API to avoid slow Yahoo Finance fetches.
  - [Backend] Optimized `/results` to skip expensive O(N log N) sorting when `defense_weight` is None.
  - [Frontend] Parallelized market highlight fetching (TW/US/Crypto) in `Dashboard.jsx`.

### v2.1.92 (2026-03-20)
- **Fast Re-score & Caching**: 
  - [Backend] Optimized `/analyze` and `/results` to re-score using sub-scores without K-line dependency.
  - [Frontend] Fixed "My List" cache key to include weights, preventing stale results.
- **UI Unification**:
  - [Frontend] Unified all strategy sliders: Left=Value, Right=Pullback.
  - [Frontend] Added strategy weight slider to "Strategy Scan" page.
- **Mirror Trading Fixes**:
  - [Backend] Normalized strategy weight scaling (0.5 ratio = 100% budget).
  - [Backend] Added $1,000,000 default balance for simulation/mock accounts.

### v2.1.89 (2026-03-19)
- **Distributed Auto-Trade Lock**: 
    - **Concurrency Fix**: Implemented an atomic distributed lock via Firestore (`acquire_daily_trade_lock`) to guarantee that only ONE Cloud Run instance can execute the daily auto-trade. This prevents duplicated multi-buys (e.g. buying 3 times at once) caused by Cloud Run auto-scaling multiple in-memory scheduler threads at the exact same minute.

### v2.1.87 (2026-03-19)
- **Sub-Order History Tracking**:
    - **Averaging Audit**: Modified the backend matching engine (`trade_engine.py`) to preserve individual batch purchase details (`qty`, `buy_price`, `time`) inside a `sub_orders` array when merging into an average-cost Position.
    - **Hover UI Details**: Upgraded the `TradingControl.jsx` frontend to feature a hidden dropdown menu under each aggregated stock. Users can now instantly recall the specific dates and prices of multiple sequential additions that constructed their current position without breaking the clean UI.

### v2.1.86 (2026-03-18)
- **Advanced Mirror Trading UI & Logic**:
    - **Strategy Allocation Slider**: Replaced individual strategy weights with a unified single ratio slider (Value vs. Pullback) for more intuitive budget splitting.
    - **Total Allocation Budget**: Introduced a single "Total Allocation" percentage input, which defines the maximum overall account balance to risk per trade.
    - **Auto-Trade Timezone Fix**: Enforced `Asia/Taipei` timezone globally in the backend (`api/main.py`) to guarantee that scheduled tasks (US 06:10, TW 14:10, Crypto 23:15) always trigger at the correct Taiwan local time, regardless of the underlying server's UTC configuration.

### v2.1.85 (2026-03-18)
- **Granular Trade Constraints**:
    - **Score-Based Weights**: Implemented independent handling for Value and Pullback strategy allocations within the core trading engine.
    - **Max Order Limit**: Added an absolute TWD cap setting per order, ensuring that even under high percentage allocations, the executed trade value is strictly capped.
    - **Safety Confirmation**: Added a mandatory high-contrast confirmation modal requiring users to explicitely click to enable live mirror trading, preventing accidental test-mode toggles.

### v2.1.82 (2026-03-18)
- **Notification System**:
    - **Email Notifications**: Integrated SMTP service to send automated trade notifications after daily auto-trade execution or TP/SL triggers.
    - **Preference Toggle**: Added a "Notification Settings" section in the System Settings page, allowing users to opt-in or out of daily trade emails.
    - **Backend Infrastructure**: Added user settings storage in Firestore and new API endpoints for preference management.

### v2.1.81 (2026-03-18)
- **UI Consistency Pass**:
    - **History Alignment**: Redesigned the "Trade History" table to match the layout and styling of the "Current Positions" table. This includes unified column headers, large/small font patterns for symbols/names, and consistent status badges.

### v2.1.80 (2026-03-18)
- **Settings Page Enhancement**:
    - **Relocated Assets**: Moved Sinopac and MAX balance cards from the Dashboard to the Settings page. This provides a cleaner dashboard view while placing account balances directly where API credentials are managed.

### v2.1.79 (2026-03-18)
- **Trade History Sorting & Precision**:
    - **Backend Sorting**: Implemented descending timestamp sorting for `/history` and `/pending` API endpoints.
    - **Timestamp Precision**: Updated the frontend to display both date and time (HH:MM) for trade history entries, improving tracking accuracy.

### v2.1.78 (2026-03-18)
- **Auto-Trade Robustness Upgrade**:
    - **Cross-Day Makeup Logic**: Refactored `ensure_fresh_scans` to support compensatory trades across different days, ensuring missed windows are always addressed.
    - **Cloud Run Optimization**: Resolved issues where Cloud Run's ephemeral nature caused missed scheduled scans by implementing a persistent last-trade timestamp check in Firestore.

### v2.1.75 (2026-03-16)
- **Trading Control UI Refactoring**:
    - **Tabbed Interface**: Removed the complex header block and implemented a clean tabbed interface to switch between "Personal" and "System" accounts.
    - **Performance Metrics**: Integrated ROI and Sync buttons directly into the tab headers for better accessibility.

### v2.1.70 (2026-03-16)
- **Simulated Trading Costs**:
    - **Fee & Tax Engine**: Implemented realistic fee and tax calculations for simulation mode (0.1425% fee, 0.3% tax for TW).
    - **Net P/L Reporting**: Trade history now reflects net realized profit after accounting for all transaction costs.

### v2.1.69 (2026-03-16)
- **MAX Order Synchronization**:
    - **Enhanced Market Discovery**: Improved synchronization logic to ensure historical trades for coins like DOT are correctly captured and cost-bases calculated.

### v2.1.68 (2026-03-16)
- **UI Robustness & Versioning**: Added visible version number in the header for diagnostic purposes.
- **Timestamp Rendering Fix**: Enhanced Date formatting logic in `TradingControl.jsx` to handle missing or `None` values gracefully.
- **Cache Invalidation**: Rebuilt and redeployed static frontend bundle to ensure latest changes are served.
