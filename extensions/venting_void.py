import discord
from discord.ext import commands

from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError


class VentingVoid(commands.Cog):

    venting_void_channel: discord.TextChannel | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    def get_void_channel(self) -> discord.TextChannel:
        if self.venting_void_channel is not None: return self.venting_void_channel

        _venting_void_channel = self.bot.get_channel(self.bot.config['ch_id']['#venting-void'])
        if not isinstance(_venting_void_channel, discord.TextChannel):
            raise ConfigError("Could not find #venting-void")

        self.venting_void_channel = _venting_void_channel
        return _venting_void_channel


    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.channel == self.get_void_channel():
            await message.delete(delay=2)

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(VentingVoid(bot))