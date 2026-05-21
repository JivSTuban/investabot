import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config
from bot.client import InvestaBot
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from storage.database import Database
from scheduler.jobs import (
    run_watchlist_scan, run_crypto_scan, log_pending_outcomes,
    run_top_movers_scan, run_universe_scan,
)
from data.sp500 import SP500_TICKERS

async def main() -> None:
    cfg = config.load()

    db = Database(cfg.database_path)
    db.init_schema()
    db.seed_universe(SP500_TICKERS, is_sp500=True)

    polygon = PolygonClient(cfg.polygon_api_key)
    coingecko = CoinGeckoClient()
    perplexity = PerplexityClient(cfg.perplexity_api_key)

    bot = InvestaBot()
    bot.cfg = cfg
    bot.db = db
    bot.polygon = polygon
    bot.coingecko = coingecko
    bot.perplexity = perplexity

    scheduler = AsyncIOScheduler()

    def get_channel():
        return bot.get_channel(cfg.discord_channel_id)

    scheduler.add_job(
        lambda: asyncio.create_task(run_watchlist_scan(db, polygon, perplexity, get_channel(), cfg)),
        "cron", hour=6, minute=30, day_of_week="mon-fri", timezone="America/New_York",
    )
    scheduler.add_job(
        lambda: asyncio.create_task(run_crypto_scan(db, coingecko, perplexity, get_channel(), cfg)),
        "interval", hours=4,
    )
    scheduler.add_job(
        lambda: asyncio.create_task(log_pending_outcomes(db, polygon)),
        "cron", hour=0, minute=0,
    )
    scheduler.add_job(
        lambda: asyncio.create_task(run_top_movers_scan(db, polygon, perplexity, get_channel(), cfg)),
        "cron", hour=6, minute=30, day_of_week="mon-fri", timezone="America/New_York",
    )
    scheduler.add_job(
        lambda: asyncio.create_task(run_universe_scan(db, polygon, perplexity, get_channel(), cfg)),
        "cron", hour=9, minute=30, day_of_week="mon-fri", timezone="America/New_York",
    )

    scheduler.start()
    try:
        await bot.start(cfg.discord_token)
    finally:
        scheduler.shutdown(wait=False)
        await polygon.close()
        await coingecko.close()
        await perplexity.close()

if __name__ == "__main__":
    asyncio.run(main())
