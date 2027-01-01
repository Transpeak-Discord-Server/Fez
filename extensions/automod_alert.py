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

        self.automod_rule_ids: list[int] = []
        for rule in self.bot.config['automod_alert_rules']:
            self.automod_rule_ids.append(self.bot.config['automod_id'][rule])

    @commands.Cog.listener()
    async def on_automod_action(self, event: discord.AutoModAction) -> None:
        if event.action.type != discord.AutoModRuleActionType.send_alert_message: return
        if event.rule_id not in self.automod_rule_ids: return

        staff_mod_logs = self.bot.get_channel(self.bot.config['ch_id']['#staff-mod-logs'])
        if not isinstance(staff_mod_logs, discord.TextChannel): return

        if event.channel_id == staff_mod_logs.id: return

        server = event.guild
        staff_alert = server.get_role(self.bot.config['rl_id']['staff-alert'])
        if staff_alert is None: return

        message_trigger = event.matched_content or "Unknown, check AutoMod message"
        user = event.member
        user_mention = user.mention if user else "A user"

        await staff_mod_logs.send(f"{staff_alert.mention}, {user_mention} said the following blocked content: \"{message_trigger}\" Please investigate!")

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(AutoModAlert(bot))


