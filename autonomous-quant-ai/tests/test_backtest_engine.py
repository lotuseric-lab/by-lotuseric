import pandas as pd
import pytest

from backtesting.engine import BacktestConfig, run_backtest


def candles():
    return pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=5, freq="5min", tz="UTC"),
        "open": [100, 100, 102, 104, 103],
        "high": [101, 103, 105, 105, 104],
        "low": [99, 99, 101, 102, 101],
        "close": [100, 102, 104, 103, 102],
    })


def test_signal_executes_no_earlier_than_next_bar_open():
    result = run_backtest(
        candles(),
        [1, 0, 0, 0, 0],
        BacktestConfig(fee_bps_per_side=0, slippage_bps_per_side=0, bars_per_year=1),
    )
    assert result.trade_count == 1
    trade = result.trades[0]
    assert trade.entry_price == 100
    assert trade.entry_time == "2026-01-01T00:05:00+00:00"
    assert trade.exit_price == 102


def test_costs_reduce_profit():
    no_cost = run_backtest(
        candles(), [1, 0, 0, 0, 0],
        BacktestConfig(fee_bps_per_side=0, slippage_bps_per_side=0, bars_per_year=1),
    )
    with_cost = run_backtest(
        candles(), [1, 0, 0, 0, 0],
        BacktestConfig(fee_bps_per_side=10, slippage_bps_per_side=5, bars_per_year=1),
    )
    assert with_cost.final_equity < no_cost.final_equity
    assert with_cost.total_fees > 0


def test_invalid_signal_is_rejected():
    with pytest.raises(ValueError):
        run_backtest(candles(), [2, 0, 0, 0, 0])


def test_duplicate_timestamps_are_rejected():
    data = candles()
    data.loc[2, "timestamp"] = data.loc[1, "timestamp"]
    with pytest.raises(ValueError):
        run_backtest(data, [0, 0, 0, 0, 0])


def test_invalid_ohlc_is_rejected():
    data = candles()
    data.loc[0, "high"] = 90
    with pytest.raises(ValueError):
        run_backtest(data, [0, 0, 0, 0, 0])
