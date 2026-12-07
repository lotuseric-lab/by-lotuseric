import pandas as pd
import pytest

from backtesting.discovery import discover_ema_candidate


def sample_data(n=160):
    close = [100 + i * 0.08 + (i % 9) * 0.35 for i in range(n)]
    return pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=n, freq="5min", tz="UTC"),
        "open": close,
        "high": [x + 0.5 for x in close],
        "low": [x - 0.5 for x in close],
        "close": close,
    })


def test_discovery_uses_chronological_holdout_and_is_repeatable():
    data = sample_data()
    kwargs = {"fast_periods": (5, 7), "slow_periods": (18, 21)}
    first = discover_ema_candidate(data, **kwargs).to_dict()
    second = discover_ema_candidate(data, **kwargs).to_dict()
    assert first == second
    assert first["split_index"] == 112
    assert first["selected_fast_period"] in (5, 7)
    assert first["selected_slow_period"] in (18, 21)
    assert "holdout" in first


def test_discovery_rejects_oversized_grid():
    with pytest.raises(ValueError):
        discover_ema_candidate(
            sample_data(),
            fast_periods=tuple(range(2, 10)),
            slow_periods=tuple(range(11, 20)),
        )


def test_discovery_rejects_short_holdout():
    with pytest.raises(ValueError):
        discover_ema_candidate(sample_data(30), fast_periods=(5,), slow_periods=(18,))
