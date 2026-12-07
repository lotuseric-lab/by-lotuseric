from __future__ import annotations

import pandas as pd


def ema_crossover_signals(
    candles: pd.DataFrame,
    *,
    fast_period: int = 9,
    slow_period: int = 21,
) -> list[int]:
    """Create close-of-bar EMA crossover regime signals.

    These signals are not orders. The backtest engine executes them no earlier
    than the next candle open. The initial warm-up region remains flat.
    """
    if fast_period < 2 or slow_period < 3:
        raise ValueError("EMA periods must be fast >= 2 and slow >= 3.")
    if fast_period >= slow_period:
        raise ValueError("fast_period must be smaller than slow_period.")
    if "close" not in candles.columns or len(candles) < slow_period:
        raise ValueError("Close prices and at least slow_period candles are required.")
    close = pd.to_numeric(candles["close"], errors="coerce")
    if close.isna().any() or (close <= 0).any():
        raise ValueError("Close prices must be finite and greater than zero.")
    fast = close.ewm(span=fast_period, adjust=False, min_periods=fast_period).mean()
    slow = close.ewm(span=slow_period, adjust=False, min_periods=slow_period).mean()
    signals = pd.Series(0, index=candles.index, dtype=int)
    ready = fast.notna() & slow.notna()
    signals.loc[ready & (fast > slow)] = 1
    signals.loc[ready & (fast < slow)] = -1
    return signals.tolist()
