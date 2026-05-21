import pytest
from unittest.mock import AsyncMock, MagicMock
from scheduler.jobs import (
    run_watchlist_scan, run_crypto_scan, log_pending_outcomes,
    run_top_movers_scan, run_universe_scan,
)


@pytest.mark.asyncio
async def test_run_watchlist_scan_skips_empty_watchlist():
    db = MagicMock()
    db.get_watchlist.return_value = {}
    polygon = AsyncMock()
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_watchlist_scan(db, polygon, perplexity, channel, cfg)
    polygon.get_ohlcv.assert_not_called()


@pytest.mark.asyncio
async def test_run_crypto_scan_skips_unknown_tickers():
    db = MagicMock()
    db.get_watchlist.return_value = {}
    coingecko = AsyncMock()
    coingecko.get_crypto_ohlcv.side_effect = ValueError("Unknown crypto ticker")
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_crypto_scan(db, coingecko, perplexity, channel, cfg, tickers=["FAKECOIN"])
    channel.send.assert_called_once()
    assert "Error" in channel.send.call_args[0][0]


@pytest.mark.asyncio
async def test_log_pending_outcomes_does_nothing_when_no_signals():
    db = MagicMock()
    db.get_signals_without_outcomes.return_value = []
    polygon = AsyncMock()
    await log_pending_outcomes(db, polygon)
    polygon.get_ohlcv.assert_not_called()


@pytest.mark.asyncio
async def test_run_top_movers_scan_skips_when_no_movers():
    db = MagicMock()
    polygon = AsyncMock()
    polygon.get_top_movers.return_value = []
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_top_movers_scan(db, polygon, perplexity, channel, cfg)
    polygon.get_ohlcv.assert_not_called()


@pytest.mark.asyncio
async def test_run_top_movers_scan_calls_ohlcv_for_each_mover():
    import pandas as pd
    db = MagicMock()
    polygon = AsyncMock()
    polygon.get_top_movers.return_value = ["AAPL", "TSLA"]
    polygon.get_ohlcv.return_value = pd.DataFrame(
        columns=["open", "high", "low", "close", "volume"]
    )
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_top_movers_scan(db, polygon, perplexity, channel, cfg)
    assert polygon.get_ohlcv.call_count == 2


@pytest.mark.asyncio
async def test_run_universe_scan_skips_empty_universe():
    db = MagicMock()
    db.get_universe_tickers.return_value = []
    polygon = AsyncMock()
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_universe_scan(db, polygon, perplexity, channel, cfg)
    polygon.get_ohlcv.assert_not_called()
