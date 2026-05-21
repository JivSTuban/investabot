import pandas as pd
import pytest
from signals.technical import add_indicators


@pytest.fixture
def ohlcv_df():
    n = 60
    close = pd.Series([100.0] * 30 + [105.0] * 30)
    return pd.DataFrame({
        "open": close, "high": close + 2,
        "low": close - 2, "close": close,
        "volume": pd.Series([1_000_000] * n),
    })


def test_add_indicators_returns_expected_columns(ohlcv_df):
    df = add_indicators(ohlcv_df)
    for col in ["rsi", "macd", "macd_signal", "ema_200", "atr", "volume_ratio"]:
        assert col in df.columns, f"Missing column: {col}"


def test_rsi_in_valid_range(ohlcv_df):
    df = add_indicators(ohlcv_df)
    rsi = df["rsi"].dropna()
    assert (rsi >= 0).all() and (rsi <= 100).all()


def test_volume_ratio_is_one_for_constant_volume(ohlcv_df):
    df = add_indicators(ohlcv_df)
    ratio = df["volume_ratio"].dropna()
    assert (ratio - 1.0).abs().max() < 0.01


def test_ema_200_is_nan_for_short_series():
    short_df = pd.DataFrame({
        "open": [100.0] * 10, "high": [102.0] * 10,
        "low": [98.0] * 10, "close": [101.0] * 10,
        "volume": [1_000_000] * 10,
    })
    df = add_indicators(short_df)
    assert df["ema_200"].isna().all()
