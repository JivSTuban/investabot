import pandas as pd
import pytest
from signals.reversal import score_reversal


def make_reversal_df(n: int = 15) -> pd.DataFrame:
    """
    15 rows. Closes 95.0..96.4 (all near the 52w low of 95.0).
    RSI: rows 0-8 = 50, rows 9-13 = [28,27,26,25,28] (dip below 30), row 14 = 33 (recovery).
    MACD: row 13 = -0.1 (below signal=0), row 14 = 0.1 (above signal=0) — bullish cross on last bar.
    """
    closes = [95.0 + 0.1 * i for i in range(n)]
    if n >= 6:
        rsi = [50.0] * (n - 6) + [28.0, 27.0, 26.0, 25.0, 28.0, 33.0][:n]
    else:
        rsi = [50.0] * n
    if n >= 2:
        macd = [0.0] * (n - 2) + [-0.1, 0.1]
    else:
        macd = [0.0] * n
    macd_signal_col = [0.0] * n
    return pd.DataFrame({
        "close": closes,
        "rsi": rsi,
        "macd": macd,
        "macd_signal": macd_signal_col,
        "ema_200": [float("nan")] * n,
        "atr": [2.0] * n,
        "volume_ratio": [1.5] * n,
    })


def test_score_reversal_fires_on_all_conditions():
    df = make_reversal_df()
    signal = score_reversal(df, "AAPL", threshold=60)
    assert signal is not None
    assert signal.ticker == "AAPL"
    assert signal.signal_type == "reversal"
    assert signal.confidence == 100


def test_score_reversal_target_is_atr_based():
    df = make_reversal_df()
    signal = score_reversal(df, "AAPL", threshold=60, atr_multiplier=1.5)
    assert signal is not None
    expected_target = round(float(df["close"].iloc[-1]) + 1.5 * 2.0, 2)
    assert signal.target_price == pytest.approx(expected_target)


def test_score_reversal_returns_none_below_threshold():
    df = make_reversal_df()
    df["rsi"] = [50.0] * 15  # never dips below 30 → 0 pts from RSI
    df["macd"] = [0.0] * 15  # no cross (0 is not > 0) → 0 pts from MACD
    signal = score_reversal(df, "AAPL", threshold=60)
    assert signal is None


def test_score_reversal_returns_none_if_too_few_rows():
    df = make_reversal_df(n=5)
    signal = score_reversal(df, "AAPL", threshold=60)
    assert signal is None


def test_score_reversal_signal_type_is_reversal():
    df = make_reversal_df()
    signal = score_reversal(df, "TSLA", threshold=60)
    assert signal is not None
    assert signal.signal_type == "reversal"
