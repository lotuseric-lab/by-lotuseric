from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    max_order_notional_usdt: float = 25.0
    max_leverage: float = 5.0
    max_trades_per_utc_day: int = 4
    daily_loss_limit_fraction: float = 0.02


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str


def check_pre_trade(
    *,
    order_notional_usdt: float,
    leverage: float,
    trades_today: int,
    daily_loss_fraction: float,
    kill_switch_active: bool,
    limits: RiskLimits = RiskLimits(),
) -> RiskDecision:
    """Deterministic gate; AI agents cannot change these limits."""
    if kill_switch_active:
        return RiskDecision(False, "Emergency kill switch is active.")
    if order_notional_usdt <= 0 or order_notional_usdt > limits.max_order_notional_usdt:
        return RiskDecision(False, "Order notional is outside the permitted limit.")
    if leverage <= 0 or leverage > limits.max_leverage:
        return RiskDecision(False, "Leverage is outside the permitted limit.")
    if trades_today >= limits.max_trades_per_utc_day:
        return RiskDecision(False, "Daily trade limit has been reached.")
    if daily_loss_fraction >= limits.daily_loss_limit_fraction:
        return RiskDecision(False, "Daily loss limit has been reached.")
    if daily_loss_fraction < 0:
        return RiskDecision(False, "Daily loss input cannot be negative.")
    return RiskDecision(True, "Pre-trade risk checks passed.")
