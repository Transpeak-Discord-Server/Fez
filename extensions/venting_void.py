# Fez/TransBot - A Discord.py bot for Transpeak
# Copyright (C) 2026 Fez project contributors
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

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