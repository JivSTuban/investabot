import discord
from datetime import date, timedelta
from typing import Optional

from config import Config
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from signals.technical import add_indicators
from signals.scorer import score_swing, score_long_term
from signals.reversal import score_reversal
from storage.database import Database
from bot.formatter import format_signal_embed


async def run_watchlist_scan(
    db: Database,
    polygon: PolygonClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
) -> None:
    """Scan all tickers in watchlist for swing and long-term signals."""
    watchlist = db.get_watchlist()
    if not watchlist:
        return
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=365)).isoformat()
    for ticker in watchlist:
        try:
            df = await polygon.get_ohlcv(ticker, from_date, to_date)
            if df.empty:
                continue
            df = add_indicators(df)
            row = df.iloc[-1]
            signal = score_swing(row, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                signal = score_long_term(row, ticker, cfg.signal_confidence_threshold)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning `{ticker}`: {e}")


async def run_crypto_scan(
    db: Database,
    coingecko: CoinGeckoClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
    tickers: Optional[list[str]] = None,
) -> None:
    """Scan crypto tickers for swing signals."""
    tickers = tickers or ["BTC", "ETH", "SOL"]
    for ticker in tickers:
        try:
            df = await coingecko.get_crypto_ohlcv(ticker)
            if df.empty:
                continue
            df = add_indicators(df)
            row = df.iloc[-1]
            signal = score_swing(row, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, "crypto_swing", signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning crypto `{ticker}`: {e}")


async def run_top_movers_scan(
    db: Database,
    polygon: PolygonClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
) -> None:
    """Scan today's top gainers and losers for swing/long-term signals."""
    try:
        tickers = await polygon.get_top_movers(limit=20)
    except Exception as e:
        await channel.send(f"⚠️ Could not fetch top movers: {e}")
        return
    if not tickers:
        return
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=365)).isoformat()
    for ticker in tickers:
        try:
            df = await polygon.get_ohlcv(ticker, from_date, to_date)
            if df.empty:
                continue
            df = add_indicators(df)
            row = df.iloc[-1]
            signal = score_swing(row, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                signal = score_long_term(row, ticker, cfg.signal_confidence_threshold)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning mover `{ticker}`: {e}")


async def run_universe_scan(
    db: Database,
    polygon: PolygonClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
) -> None:
    """Scan S&P 500 + custom universe for reversal/discount signals."""
    tickers = db.get_universe_tickers()
    if not tickers:
        return
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=365)).isoformat()
    for ticker in tickers:
        try:
            df = await polygon.get_ohlcv(ticker, from_date, to_date)
            if df.empty:
                continue
            df = add_indicators(df)
            signal = score_reversal(df, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning universe `{ticker}`: {e}")


async def log_pending_outcomes(db: Database, polygon: PolygonClient) -> None:
    """Log outcomes for signals without them (7d and 30d prices)."""
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=2)).isoformat()
    for days in [7, 30]:
        for s in db.get_signals_without_outcomes(days_ago=days):
            try:
                df = await polygon.get_ohlcv(s["ticker"], from_date, to_date)
                if df.empty:
                    continue
                current_price = float(df.iloc[-1]["close"])
                entry_price = s["price_at_signal"]
                hit_target = current_price > entry_price * 1.05
                db.save_outcome(
                    signal_id=s["id"],
                    price_7d=current_price if days == 7 else None,
                    price_30d=current_price if days == 30 else None,
                    hit_target=hit_target,
                )
            except Exception:
                pass
