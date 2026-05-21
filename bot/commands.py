import discord
from discord import app_commands
from discord.ext import commands
from datetime import date, timedelta

from config import Config
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from signals.technical import add_indicators
from signals.scorer import score_swing, score_long_term
from storage.database import Database
from bot.formatter import format_signal_embed, format_accuracy_text, format_signals_list


class InvestaCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cfg: Config = bot.cfg
        self.db: Database = bot.db
        self.polygon: PolygonClient = bot.polygon
        self.coingecko: CoinGeckoClient = bot.coingecko
        self.perplexity: PerplexityClient = bot.perplexity

    @app_commands.command(name="analyze", description="Full technical + sentiment analysis for a ticker")
    async def analyze(self, interaction: discord.Interaction, ticker: str) -> None:
        await interaction.response.defer()
        ticker = ticker.upper()
        to_date = date.today().isoformat()
        from_date = (date.today() - timedelta(days=365)).isoformat()
        df = await self.polygon.get_ohlcv(ticker, from_date, to_date)
        if df.empty:
            await interaction.followup.send(f"No data found for `{ticker}`.")
            return
        df = add_indicators(df)
        row = df.iloc[-1]
        signal = score_swing(row, ticker, self.cfg.signal_confidence_threshold, self.cfg.atr_target_multiplier)
        if signal is None:
            signal = score_long_term(row, ticker, self.cfg.signal_confidence_threshold)
        if signal is None:
            await interaction.followup.send(f"No buy signal for `{ticker}` — confidence below threshold.")
            return
        sentiment = await self.perplexity.query_sentiment(ticker)
        if sentiment.suppress:
            await interaction.followup.send(
                f"⚠️ Signal for `{ticker}` suppressed — negative news.\n📰 {sentiment.summary}"
            )
            return
        self.db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
        await interaction.followup.send(embed=format_signal_embed(signal, sentiment))

    @app_commands.command(name="watchlist", description="Manage your watchlist: add | remove | show")
    @app_commands.describe(action="add, remove, or show", ticker="Ticker symbol (omit for show)")
    async def watchlist(self, interaction: discord.Interaction, action: str, ticker: str = "") -> None:
        action = action.lower()
        if action == "add" and ticker:
            self.db.add_to_watchlist(ticker.upper())
            await interaction.response.send_message(f"Added `{ticker.upper()}` to watchlist.")
        elif action == "remove" and ticker:
            self.db.remove_from_watchlist(ticker.upper())
            await interaction.response.send_message(f"Removed `{ticker.upper()}` from watchlist.")
        elif action == "show":
            wl = self.db.get_watchlist()
            if not wl:
                await interaction.response.send_message("Your watchlist is empty.")
            else:
                tickers = ", ".join(f"`{t}`" for t in sorted(wl))
                await interaction.response.send_message(f"**Watchlist:** {tickers}")
        else:
            await interaction.response.send_message("Usage: `/watchlist add|remove|show [ticker]`")

    @app_commands.command(name="signals", description="Show buy signals fired in the last 24 hours")
    async def signals(self, interaction: discord.Interaction) -> None:
        recent = self.db.get_recent_signals(hours=24)
        await interaction.response.send_message(format_signals_list(recent))

    @app_commands.command(name="accuracy", description="Show signal hit rate from the knowledge base")
    async def accuracy(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(format_accuracy_text(self.db.get_accuracy()))

    @app_commands.command(name="hold", description="Recommended hold duration for a recently signaled ticker")
    async def hold(self, interaction: discord.Interaction, ticker: str) -> None:
        recent = self.db.get_recent_signals(hours=168)
        match = next((s for s in recent if s["ticker"] == ticker.upper()), None)
        if match is None:
            await interaction.response.send_message(f"No recent signal for `{ticker.upper()}` in the past 7 days.")
            return
        duration = "5–15 days" if match["signal_type"] == "swing" else "3–12 months"
        await interaction.response.send_message(
            f"**{ticker.upper()}** — {match['signal_type'].replace('_', ' ').title()}\n⏱ Suggested hold: {duration}"
        )
