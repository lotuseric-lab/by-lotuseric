import pandas as pd
import pytest

from backtesting.signals import ema_crossover_signals


def test_ema_signals_stay_flat_during_warmup():
    frame = pd.DataFrame({"close": [100, 101, 102, 103, 104, 105]})
    signals = ema_crossover_signals(frame, fast_period=2, slow_period=4)
    assert signals[:3] == [0, 0, 0]
    assert len(signals) == len(frame)


def test_fast_period_must_be_less_than_slow_period():
    frame = pd.DataFrame({"close": [100, 101, 102, 103]})
    with pytest.raises(ValueError):
        ema_crossover_signals(frame, fast_period=4, slow_period=3)


def test_missing_close_prices_are_rejected():
    frame = pd.DataFrame({"close": [100, None, 102, 103]})
    with pytest.raises(ValueError):
        ema_crossover_signals(frame, fast_period=2, slow_period=3)
