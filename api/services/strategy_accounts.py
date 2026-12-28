STRATEGY_ACCOUNTS = {
    "system_auto": {
        "user_id": "system_auto",
        "strategy_key": "rover",
        "label": "Rover Rules",
        "short_label": "Rover",
        # TW removed 2026-12-29: Eric TW (gate+regime) expectancy +4.47%/trade
        # vs Rover TW +2.57% in backtest; TW entries are Eric-only now.
        # Exit checks still cover existing Rover TW positions.
        "markets": ["US", "CRYPTO"],
        "mirror_followers": True,
        "send_notifications": True,
    },
    "system_eric": {
        "user_id": "system_eric",
        "strategy_key": "eric",
        "label": "Eric Rules",
        "short_label": "Eric",
        "markets": ["US", "CRYPTO"],
        "mirror_followers": True,
        "send_notifications": True,
    },
    "system_eric": {
        "user_id": "system_eric",
        "strategy_key": "eric",
        "label": "Eric Rules",
        "short_label": "Eric",
        "markets": ["TW"],
        "mirror_followers": False,
        "send_notifications": False,
    },
}

# [v2.8.0] Per-market risk parameters. The three markets have fundamentally
# different volatility / crash profiles, so TP/SL/position sizing are separated:
#   - TW:    lowest win rate, strict SL to cap slippage
#   - US:    strongest performer, wider SL allowed, TP raised to let winners run
#   - CRYPTO: crash-prone -> hard stop handled separately; half-size positions
#             and a wider normal SL to avoid noise, larger TP to catch runs.
# [v2.8.3] Entry gates from 2026-12-28 backtest (2y, costs included):
#   - min_score 65 in all markets raised expectancy per trade everywhere
#     (TW +0.30->+1.50, US +4.40->+5.65, CRYPTO -0.23->+0.74). The score
#     discriminates; the flaw was being forced to buy the daily top pick.
#   - regime_filter (index > MA200) helped TW only (combined TW expectancy
#     +2.57, drawdown halved) and hurt US/CRYPTO, so it is TW-only.
MARKET_PARAMS = {
    "TW": {"tp_pct": 25.0, "sl_pct": -5.0, "sip_multiplier": 1.0, "min_score": 65.0, "regime_filter": True},
    "US": {"tp_pct": 25.0, "sl_pct": -10.0, "sip_multiplier": 1.0, "min_score": 65.0, "regime_filter": False},
    "CRYPTO": {"tp_pct": 30.0, "sl_pct": -10.0, "sip_multiplier": 0.5, "min_score": 75.0,  # backtest 2026-12-29: exp +4.35%/trade PF 1.72 at >=75 vs +0.82% PF 1.12 at >=65 "regime_filter": False},
}


def passes_entry_gates(score, market_type, regime=None):
    """Return (ok, reason). regime: dict from scan pool with above_ma200,
    or None when unavailable (old pool / index fetch failed -> warn, allow)."""
    params = get_market_params(market_type)
    min_score = params.get("min_score", 0)
    if score is None or float(score) < min_score:
        return False, f"score {score} below min_score {min_score} for {market_type}"
    if params.get("regime_filter"):
        if regime is None or regime.get("above_ma200") is None:
            return True, "regime data unavailable, allowing trade"
        if not regime.get("above_ma200"):
            return False, f"{market_type} index below MA200 (regime filter)"
    return True, "ok"


def get_market_params(market_type: str):
    return MARKET_PARAMS.get(market_type, MARKET_PARAMS["TW"])


def list_strategy_accounts():
    return list(STRATEGY_ACCOUNTS.values())


def list_strategy_account_ids():
    return list(STRATEGY_ACCOUNTS.keys())


def get_strategy_account(user_id: str):
    return STRATEGY_ACCOUNTS.get(user_id)


def is_system_strategy_account(user_id: str) -> bool:
    return user_id in STRATEGY_ACCOUNTS


def supports_market(user_id: str, market_type: str) -> bool:
    cfg = get_strategy_account(user_id)
    return bool(cfg and market_type in cfg.get("markets", []))
