from dataclasses import dataclass

from app.core.config import settings


@dataclass(frozen=True)
class SafetyDecision:
    allowed: bool
    reason: str


def order_submission_decision(*, requested_mode: str) -> SafetyDecision:
    """Fail closed: this bootstrap does not implement order submission."""
    if requested_mode.lower() == "live":
        return SafetyDecision(False, "Live trading is disabled in this project.")
    if requested_mode.lower() == "demo":
        return SafetyDecision(False, "Demo order submission is not implemented yet.")
    return SafetyDecision(False, "Order submission is not implemented; paper mode is simulation only.")


def assert_safe_configuration() -> None:
    if settings.live_trading_enabled:
        raise RuntimeError("LIVE_TRADING_ENABLED must remain false in this bootstrap.")
    if settings.trading_mode.lower() not in {"paper", "demo"}:
        raise RuntimeError("TRADING_MODE must be paper or demo; live is prohibited.")
