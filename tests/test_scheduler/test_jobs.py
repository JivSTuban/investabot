import pytest
from unittest.mock import AsyncMock, MagicMock
from scheduler.jobs import run_watchlist_scan, run_crypto_scan, log_pending_outcomes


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
