# tests/test_storage/test_database.py
import pytest
from datetime import datetime
from storage.database import Database

@pytest.fixture
def db():
    d = Database(":memory:")
    d.init_schema()
    return d

def test_save_and_get_signal(db):
    signal_id = db.save_signal(
        ticker="AAPL",
        signal_type="swing",
        confidence=75,
        price_at_signal=182.45,
        timestamp=datetime(2026, 5, 21, 9, 30),
    )
    signals = db.get_recent_signals(hours=24)
    assert len(signals) == 1
    assert signals[0]["ticker"] == "AAPL"
    assert signals[0]["confidence"] == 75
    assert signals[0]["id"] == signal_id

def test_add_and_get_watchlist(db):
    db.add_to_watchlist("TSLA", notes="momentum play")
    wl = db.get_watchlist()
    assert "TSLA" in wl
    assert wl["TSLA"]["notes"] == "momentum play"

def test_remove_from_watchlist(db):
    db.add_to_watchlist("MSFT")
    db.remove_from_watchlist("MSFT")
    assert "MSFT" not in db.get_watchlist()

def test_save_outcome_and_get_accuracy(db):
    signal_id = db.save_signal("NVDA", "swing", 80, 500.0, datetime(2026, 5, 1))
    db.save_outcome(signal_id, price_7d=540.0, price_30d=None, hit_target=True)
    accuracy = db.get_accuracy()
    assert accuracy["swing"]["total"] == 1
    assert accuracy["swing"]["hits"] == 1

def test_get_accuracy_empty(db):
    assert db.get_accuracy() == {}

def test_get_signals_without_outcomes(db):
    from datetime import timedelta
    old_ts = datetime(2026, 5, 1)
    db.save_signal("GOOG", "long_term", 70, 170.0, old_ts)
    pending = db.get_signals_without_outcomes(days_ago=7)
    assert any(s["ticker"] == "GOOG" for s in pending)

def test_add_and_get_universe_tickers(db):
    db.add_to_universe("TSLA", is_sp500=False)
    db.add_to_universe("AAPL", is_sp500=True)
    tickers = db.get_universe_tickers()
    assert "TSLA" in tickers
    assert "AAPL" in tickers

def test_remove_from_universe(db):
    db.add_to_universe("TSLA")
    db.remove_from_universe("TSLA")
    assert "TSLA" not in db.get_universe_tickers()

def test_get_custom_universe_excludes_sp500(db):
    db.add_to_universe("AAPL", is_sp500=True)
    db.add_to_universe("TSLA", is_sp500=False)
    custom = db.get_custom_universe()
    assert "TSLA" in custom
    assert "AAPL" not in custom

def test_seed_universe_is_idempotent(db):
    db.seed_universe(["AAPL", "MSFT"], is_sp500=True)
    db.seed_universe(["AAPL", "MSFT"], is_sp500=True)
    tickers = db.get_universe_tickers()
    assert tickers.count("AAPL") == 1
    assert tickers.count("MSFT") == 1
