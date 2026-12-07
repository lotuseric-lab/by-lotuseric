from __future__ import annotations

import pandas as pd


def multi_factor_signals(
    candles: pd.DataFrame,
    *,
    fast_ema: int = 9,
    slow_ema: int = 21,
    rsi_period: int = 14,
    stoch_period: int = 9,
    stoch_smooth: int = 3,
    atr_period: int = 14,
    volume_period: int = 20,
    min_atr_pct: float = 0.0012,
    min_volume_ratio: float = 0.80,
) -> list[int]:
    """Create causal long/short regime signals from closed OHLCV candles.

    A signal is formed only from the current candle and earlier observations.
    The execution engine must still fill at the following candle open.
    This is a research baseline, not an order recommendation.
    """
    if not 2 <= fast_ema < slow_ema <= 500:
        raise ValueError("EMA periods must satisfy 2 <= fast_ema < slow_ema <= 500.")
    if min(rsi_period, stoch_period, stoch_smooth, atr_period, volume_period) < 2:
        raise ValueError("Indicator periods must be at least 2.")
    if not 0 <= min_atr_pct or not 0 <= min_volume_ratio:
        raise ValueError("ATR and volume thresholds cannot be negative.")
    required = {"open", "high", "low", "close", "volume"}
    if required - set(candles.columns):
        raise ValueError(f"Missing columns: {sorted(required - set(candles.columns))}")
    data = candles.copy()
    for column in required:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    values = data[list(required)].to_numpy(dtype=float)
    if not pd.notna(values).all() or (data[["open", "high", "low", "close"]] <= 0).any().any() or (data["volume"] < 0).any():
        raise ValueError("OHLCV values must be finite; prices positive and volume non-negative.")
    if (data["high"] < data[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Candle high is inconsistent with OHLC values.")
    if (data["low"] > data[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Candle low is inconsistent with OHLC values.")

    close, high, low, volume = data["close"], data["high"], data["low"], data["volume"]
    ema_fast = close.ewm(span=fast_ema, adjust=False, min_periods=fast_ema).mean()
    ema_slow = close.ewm(span=slow_ema, adjust=False, min_periods=slow_ema).mean()

    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.ewm(alpha=1 / rsi_period, adjust=False, min_periods=rsi_period).mean()
    avg_loss = losses.ewm(alpha=1 / rsi_period, adjust=False, min_periods=rsi_period).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100)
    rsi = rsi.mask((avg_loss == 0) & (avg_gain == 0), 50)

    lowest = low.rolling(stoch_period, min_periods=stoch_period).min()
    highest = high.rolling(stoch_period, min_periods=stoch_period).max()
    spread = (highest - lowest).replace(0, float("nan"))
    stoch_k = ((close - lowest) / spread * 100).rolling(stoch_smooth, min_periods=stoch_smooth).mean()
    stoch_d = stoch_k.rolling(3, min_periods=3).mean()

    previous_close = close.shift(1)
    true_range = pd.concat(
        [(high - low), (high - previous_close).abs(), (low - previous_close).abs()],
        axis=1,
    ).max(axis=1)
    atr = true_range.ewm(alpha=1 / atr_period, adjust=False, min_periods=atr_period).mean()
    atr_pct = atr / close
    volume_mean = volume.shift(1).rolling(volume_period, min_periods=volume_period).mean()
    volume_ratio = volume / volume_mean.replace(0, float("nan"))

    ready = (
        ema_fast.notna() & ema_slow.notna() & rsi.notna()
        & stoch_k.notna() & stoch_d.notna() & atr_pct.notna()
        & volume_ratio.notna()
    )
    long_ok = ready & (ema_fast > ema_slow) & (rsi > 50) & (stoch_k > stoch_d) & (atr_pct >= min_atr_pct) & (volume_ratio >= min_volume_ratio)
    short_ok = ready & (ema_fast < ema_slow) & (rsi < 50) & (stoch_k < stoch_d) & (atr_pct >= min_atr_pct) & (volume_ratio >= min_volume_ratio)
    signals = pd.Series(0, index=data.index, dtype=int)
    signals.loc[long_ok] = 1
    signals.loc[short_ok] = -1
    return signals.tolist()
