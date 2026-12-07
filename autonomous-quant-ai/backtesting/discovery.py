from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import product

import pandas as pd

from backtesting.engine import BacktestConfig, run_backtest
from backtesting.signals import ema_crossover_signals


@dataclass(frozen=True)
class DiscoveryCandidate:
    fast_period: int
    slow_period: int
    train_return: float
    train_max_drawdown: float
    train_trade_count: int


@dataclass(frozen=True)
class DiscoveryReport:
    selected_fast_period: int
    selected_slow_period: int
    train_candidates: tuple[DiscoveryCandidate, ...]
    holdout_return: float
    holdout_max_drawdown: float
    holdout_trade_count: int
    holdout_win_rate: float
    split_index: int

    def to_dict(self) -> dict:
        return {
            "selected_fast_period": self.selected_fast_period,
            "selected_slow_period": self.selected_slow_period,
            "train_candidates": [asdict(item) for item in self.train_candidates],
            "holdout": {
                "total_return": self.holdout_return,
                "max_drawdown": self.holdout_max_drawdown,
                "trade_count": self.holdout_trade_count,
                "win_rate": self.holdout_win_rate,
            },
            "split_index": self.split_index,
            "selection_rule": "highest training net return; chronological holdout evaluated once",
            "warning": "One holdout is not proof of robustness. Funding, contract multipliers, liquidation and walk-forward testing remain outstanding.",
        }


def discover_ema_candidate(
    candles: pd.DataFrame,
    *,
    fast_periods: tuple[int, ...] = (5, 7, 9, 12),
    slow_periods: tuple[int, ...] = (18, 21, 26, 34),
    train_fraction: float = 0.70,
    config: BacktestConfig = BacktestConfig(),
) -> DiscoveryReport:
    """Select parameters on an earlier chronological segment, then test once on later data."""
    if not 0.5 <= train_fraction <= 0.85:
        raise ValueError("train_fraction must be between 0.50 and 0.85.")
    if not fast_periods or not slow_periods:
        raise ValueError("Parameter grids cannot be empty.")
    pairs = [(fast, slow) for fast, slow in product(fast_periods, slow_periods) if 2 <= fast < slow <= 500]
    if not pairs or len(pairs) > 50:
        raise ValueError("Provide 1 to 50 valid fast/slow parameter pairs.")
    if "timestamp" not in candles.columns or "close" not in candles.columns:
        raise ValueError("Candles must include timestamp and close.")
    split = int(len(candles) * train_fraction)
    longest = max(slow for _, slow in pairs)
    if split < longest + 3 or len(candles) - split < longest + 3:
        raise ValueError("Both train and holdout segments need at least longest EMA period plus three candles.")

    data = candles.copy().reset_index(drop=True)
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="raise")
    if data["timestamp"].duplicated().any() or not data["timestamp"].is_monotonic_increasing:
        raise ValueError("Candle timestamps must be unique and increasing.")

    candidates: list[DiscoveryCandidate] = []
    for fast, slow in pairs:
        signals = ema_crossover_signals(data, fast_period=fast, slow_period=slow)
        train_result = run_backtest(data.iloc[:split].reset_index(drop=True), signals[:split], config)
        candidates.append(DiscoveryCandidate(
            fast_period=fast,
            slow_period=slow,
            train_return=train_result.total_return,
            train_max_drawdown=train_result.max_drawdown,
            train_trade_count=train_result.trade_count,
        ))

    # Stable tie-breaking prevents random or non-reproducible candidate selection.
    candidates.sort(key=lambda item: (-item.train_return, item.train_max_drawdown, item.fast_period, item.slow_period))
    selected = candidates[0]
    selected_signals = ema_crossover_signals(
        data, fast_period=selected.fast_period, slow_period=selected.slow_period
    )
    holdout = run_backtest(
        data.iloc[split:].reset_index(drop=True),
        selected_signals[split:],
        config,
    )
    return DiscoveryReport(
        selected_fast_period=selected.fast_period,
        selected_slow_period=selected.slow_period,
        train_candidates=tuple(candidates),
        holdout_return=holdout.total_return,
        holdout_max_drawdown=holdout.max_drawdown,
        holdout_trade_count=holdout.trade_count,
        holdout_win_rate=holdout.win_rate,
        split_index=split,
    )
