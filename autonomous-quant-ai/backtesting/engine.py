from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite, sqrt
from typing import Sequence

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class BacktestConfig:
    initial_equity: float = 1_000.0
    position_fraction: float = 0.10
    leverage: float = 1.0
    fee_bps_per_side: float = 5.0
    slippage_bps_per_side: float = 2.0
    bars_per_year: int = 365 * 24 * 12  # 5-minute crypto bars
    liquidate_at_end: bool = True


@dataclass(frozen=True)
class CompletedTrade:
    side: str
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    quantity: float
    gross_pnl: float
    fees: float
    net_pnl: float
    return_on_entry_equity: float


@dataclass(frozen=True)
class BacktestResult:
    initial_equity: float
    final_equity: float
    total_return: float
    max_drawdown: float
    annualized_sharpe: float
    trade_count: int
    win_rate: float
    profit_factor: float | None
    total_fees: float
    equity_curve: tuple[float, ...]
    trades: tuple[CompletedTrade, ...]

    def to_dict(self) -> dict:
        return {
            **asdict(self),
            "trades": [asdict(trade) for trade in self.trades],
        }


@dataclass
class _OpenPosition:
    side: int
    entry_time: pd.Timestamp
    entry_price: float
    quantity: float
    entry_fee: float
    entry_equity: float


def _validate_inputs(frame: pd.DataFrame, signals: Sequence[int]) -> pd.DataFrame:
    required = {"timestamp", "open", "high", "low", "close"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing OHLC columns: {sorted(missing)}")
    if len(frame) < 3:
        raise ValueError("At least three candles are required.")
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="raise")
    if data["timestamp"].duplicated().any() or not data["timestamp"].is_monotonic_increasing:
        raise ValueError("Candle timestamps must be unique and strictly increasing.")
    prices = data[["open", "high", "low", "close"]].to_numpy(dtype=float)
    if not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("OHLC prices must be finite and greater than zero.")
    if (data["high"] < data[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Candle high is inconsistent with OHLC values.")
    if (data["low"] > data[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Candle low is inconsistent with OHLC values.")
    if len(signals) != len(data):
        raise ValueError("There must be exactly one signal per candle.")
    signal_array = np.asarray(signals)
    if not np.isin(signal_array, [-1, 0, 1]).all():
        raise ValueError("Signals must be -1 (short), 0 (flat), or 1 (long).")
    data["signal"] = signal_array.astype(int)
    return data.reset_index(drop=True)


def run_backtest(
    candles: pd.DataFrame,
    signals: Sequence[int],
    config: BacktestConfig = BacktestConfig(),
) -> BacktestResult:
    """Run a single-position simulation with next-open fills.

    A signal observed at candle close i can only trade at candle open i+1.
    Fees and slippage are charged on both entry and exit. Funding is not
    modelled and must be added before treating perpetual results as complete.
    """
    numeric_config = (config.initial_equity, config.position_fraction, config.leverage, config.fee_bps_per_side, config.slippage_bps_per_side)
    if not all(isfinite(value) for value in numeric_config):
        raise ValueError("Backtest configuration values must be finite.")
    if config.initial_equity <= 0:
        raise ValueError("Initial equity must be positive.")
    if not 0 < config.position_fraction <= 1:
        raise ValueError("Position fraction must be in (0, 1].")
    if not 0 < config.leverage <= 5:
        raise ValueError("Leverage must be in (0, 5].")
    if min(config.fee_bps_per_side, config.slippage_bps_per_side) < 0:
        raise ValueError("Fees and slippage cannot be negative.")
    if config.bars_per_year <= 0:
        raise ValueError("bars_per_year must be positive.")

    data = _validate_inputs(candles, signals)
    cash = float(config.initial_equity)
    position: _OpenPosition | None = None
    trades: list[CompletedTrade] = []
    equity_curve: list[float] = []
    total_fees = 0.0
    fee_rate = config.fee_bps_per_side / 10_000.0
    slip_rate = config.slippage_bps_per_side / 10_000.0

    def close_position(timestamp: pd.Timestamp, raw_price: float) -> None:
        nonlocal cash, position, total_fees
        assert position is not None
        exit_price = raw_price * (1 - position.side * slip_rate)
        gross = position.side * (exit_price - position.entry_price) * position.quantity
        exit_fee = abs(exit_price * position.quantity) * fee_rate
        fees = position.entry_fee + exit_fee
        net = gross - fees
        cash += gross - exit_fee
        total_fees += exit_fee
        trades.append(CompletedTrade(
            side="long" if position.side == 1 else "short",
            entry_time=position.entry_time.isoformat(),
            exit_time=timestamp.isoformat(),
            entry_price=position.entry_price,
            exit_price=exit_price,
            quantity=position.quantity,
            gross_pnl=gross,
            fees=fees,
            net_pnl=net,
            return_on_entry_equity=net / position.entry_equity if position.entry_equity else 0.0,
        ))
        position = None

    for index, row in data.iterrows():
        # Only the previous candle's close signal is actionable at this open.
        if index > 0:
            desired = int(data.iloc[index - 1]["signal"])
            if position is not None and desired != position.side:
                close_position(row["timestamp"], float(row["open"]))
            if position is None and desired != 0:
                raw_entry = float(row["open"])
                entry_price = raw_entry * (1 + desired * slip_rate)
                equity_at_entry = cash
                notional = equity_at_entry * config.position_fraction * config.leverage
                quantity = notional / entry_price
                entry_fee = notional * fee_rate
                cash -= entry_fee
                total_fees += entry_fee
                position = _OpenPosition(
                    side=desired,
                    entry_time=row["timestamp"],
                    entry_price=entry_price,
                    quantity=quantity,
                    entry_fee=entry_fee,
                    entry_equity=equity_at_entry,
                )

        mark_equity = cash
        if position is not None:
            mark_equity += position.side * (
                float(row["close"]) - position.entry_price
            ) * position.quantity
        equity_curve.append(mark_equity)

    if position is not None and config.liquidate_at_end:
        last = data.iloc[-1]
        close_position(last["timestamp"], float(last["close"]))
        equity_curve[-1] = cash

    curve = np.asarray(equity_curve, dtype=float)
    returns = np.diff(curve) / curve[:-1]
    if len(returns) > 1 and returns.std(ddof=1) > 0:
        sharpe = float(returns.mean() / returns.std(ddof=1) * sqrt(config.bars_per_year))
    else:
        sharpe = 0.0
    peaks = np.maximum.accumulate(curve)
    drawdowns = np.divide(curve - peaks, peaks, out=np.zeros_like(curve), where=peaks != 0)
    wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
    losses = [-trade.net_pnl for trade in trades if trade.net_pnl < 0]
    gross_losses = sum(losses)
    profit_factor = sum(wins) / gross_losses if gross_losses else (None if wins else 0.0)
    final_equity = float(curve[-1])
    return BacktestResult(
        initial_equity=config.initial_equity,
        final_equity=final_equity,
        total_return=final_equity / config.initial_equity - 1,
        max_drawdown=float(abs(drawdowns.min())),
        annualized_sharpe=sharpe,
        trade_count=len(trades),
        win_rate=sum(1 for trade in trades if trade.net_pnl > 0) / len(trades) if trades else 0.0,
        profit_factor=float(profit_factor),
        total_fees=total_fees,
        equity_curve=tuple(float(value) for value in curve),
        trades=tuple(trades),
    )
