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


class AutoModAlert(commands.Cog):

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        staff_mod_logs = self.bot.get_channel(self.bot.config['ch_id']['#staff-mod-logs'])
        if not isinstance(staff_mod_logs, discord.TextChannel): return

        transpeak = message.guild
        if transpeak is None: return
        staff_alert = transpeak.get_role(self.bot.config['rl_id']['staff-alert'])
        if staff_alert is None: return

        message_embeds = message.embeds
        if not message_embeds: return

        message_channel = message.channel
        if message_channel != staff_mod_logs: return

        embed = message_embeds[0]

        if embed.type != "auto_moderation_message": return  # type: ignore[comparison-overlap]

        fields = embed.fields
        if not fields: return

        if fields[0].value not in self.bot.config['automod_alert_rules']: return

        await staff_mod_logs.send(f"{staff_alert.mention} Discord AutoMod blocked a message, please investigate!")

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(AutoModAlert(bot))


