import discord
from discord.ext import commands


class InvestaBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        from bot.commands import InvestaCog
        await self.add_cog(InvestaCog(self))
        await self.tree.sync()

    async def on_ready(self) -> None:
        print(f"InvestaBot online as {self.user}")
