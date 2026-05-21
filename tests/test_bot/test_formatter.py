import pytest
from datetime import datetime
from signals.scorer import Signal
from ai.perplexity_client import SentimentResult
from bot.formatter import format_signal_embed, format_accuracy_text, format_signals_list


def make_signal(**kwargs) -> Signal:
    defaults = dict(
        ticker="AAPL", signal_type="swing", confidence=78,
        price=182.45, rsi=32.0, macd_cross=True, volume_ratio=2.1,
        above_200_ema=True, atr=2.5, target_price=186.20,
        timestamp=datetime(2026, 5, 21, 9, 30),
    )
    defaults.update(kwargs)
    return Signal(**defaults)


def make_sentiment(**kwargs) -> SentimentResult:
    defaults = dict(ticker="AAPL", sentiment="positive",
                    summary="Strong demand, no near-term risks.", suppress=False)
    defaults.update(kwargs)
    return SentimentResult(**defaults)


def test_signal_embed_title_contains_ticker_and_type():
    embed = format_signal_embed(make_signal(), make_sentiment())
    assert "AAPL" in embed.title
    assert "Swing" in embed.title


def test_signal_embed_shows_confidence():
    embed = format_signal_embed(make_signal(), make_sentiment())
    field_values = {f.name: f.value for f in embed.fields}
    assert "78" in field_values.get("Confidence", "")


def test_suppressed_signal_adds_warning_marker():
    embed = format_signal_embed(
        make_signal(),
        make_sentiment(sentiment="negative", suppress=True),
    )
    assert "⚠" in embed.title or any("⚠" in f.value for f in embed.fields)


def test_format_accuracy_empty_returns_no_history_message():
    text = format_accuracy_text({})
    assert "No signal history" in text


def test_format_accuracy_shows_percentage():
    text = format_accuracy_text({"swing": {"total": 10, "hits": 7}})
    assert "70%" in text
    assert "swing" in text.lower()


def test_format_signals_list_empty():
    assert "No signals" in format_signals_list([])


def test_format_signals_list_contains_ticker():
    signals = [{"ticker": "NVDA", "signal_type": "swing", "confidence": 85,
                "price_at_signal": 500.0, "timestamp": "2026-05-21T09:30:00"}]
    text = format_signals_list(signals)
    assert "NVDA" in text and "85" in text

def test_reversal_signal_has_discount_prefix():
    signal = make_signal(signal_type="reversal", target_price=100.0)
    embed = format_signal_embed(signal, make_sentiment())
    assert "📉" in embed.title
    assert "DISCOUNT SIGNAL" in embed.title

def test_reversal_label_appears_in_title():
    signal = make_signal(signal_type="reversal")
    embed = format_signal_embed(signal, make_sentiment())
    assert "Reversal" in embed.title

def test_reversal_hold_is_2_8_weeks():
    signal = make_signal(signal_type="reversal", target_price=100.0)
    embed = format_signal_embed(signal, make_sentiment())
    field_values = {f.name: f.value for f in embed.fields}
    assert "2–8 weeks" in field_values.get("Suggested Hold", "")
