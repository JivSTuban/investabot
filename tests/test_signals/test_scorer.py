# tests/test_signals/test_scorer.py
import pandas as pd
import pytest
from datetime import datetime
from signals.scorer import score_swing, score_long_term, Signal

def make_row(**kwargs) -> pd.Series:
    defaults = {
        "close": 100.0, "rsi": 30.0,
        "macd": 0.5, "macd_signal": 0.3,
        "ema_200": 90.0, "atr": 2.0, "volume_ratio": 2.0,
    }
    defaults.update(kwargs)
    return pd.Series(defaults)

def test_swing_signal_fires_on_all_conditions():
    row = make_row(rsi=30.0, macd=0.5, macd_signal=0.3, volume_ratio=2.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert signal is not None
    assert signal.ticker == "AAPL"
    assert signal.signal_type == "swing"
    assert signal.confidence >= 60
    assert signal.target_price == pytest.approx(100.0 + 1.5 * 2.0)

def test_swing_signal_none_when_confidence_below_threshold():
    row = make_row(rsi=50.0, macd=-0.1, macd_signal=0.0, volume_ratio=1.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert signal is None

def test_long_term_signal_fires_on_all_conditions():
    row = make_row(rsi=50.0, close=100.0, ema_200=90.0, volume_ratio=1.0)
    signal = score_long_term(row, "MSFT", threshold=60)
    assert signal is not None
    assert signal.signal_type == "long_term"
    assert signal.target_price is None

def test_long_term_signal_none_when_below_ema():
    row = make_row(rsi=50.0, close=80.0, ema_200=90.0)
    signal = score_long_term(row, "MSFT", threshold=60)
    assert signal is None

def test_signal_has_timestamp():
    row = make_row(rsi=30.0, macd=0.5, macd_signal=0.3, volume_ratio=2.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert isinstance(signal.timestamp, datetime)
