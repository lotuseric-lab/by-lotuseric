import pandas as pd
import pytest

from backtesting.multi_factor import multi_factor_signals


def sample_data(n=240):
    close = [100 + i * 0.08 + (i % 11) * 0.3 for i in range(n)]
    return pd.DataFrame({
        "open": close,
        "high": [x + 0.6 for x in close],
        "low": [x - 0.6 for x in close],
        "close": close,
        "volume": [1000 + (i % 7) * 50 for i in range(n)],
    })


def test_multi_factor_signals_are_deterministic_and_warmup_is_flat():
    data = sample_data()
    first = multi_factor_signals(data)
    second = multi_factor_signals(data)
    assert first == second
    assert first[:20] == [0] * 20
    assert set(first) <= {-1, 0, 1}


def test_multi_factor_signals_require_volume_and_ohlc():
    data = sample_data()
    data["volume"] = 0
    assert set(multi_factor_signals(data)) == {0}
    with pytest.raises(ValueError):
        multi_factor_signals(data.drop(columns=["volume"]))


def test_multi_factor_signals_reject_inconsistent_candles():
    data = sample_data()
    data.loc[100, "high"] = data.loc[100, "close"] - 1
    with pytest.raises(ValueError):
        multi_factor_signals(data)
