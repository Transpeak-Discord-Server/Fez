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
import datetime

from discord import app_commands
from discord.ext import commands

from shared.utils.permissions import permission_check, Level, has_permission
from shared.transpeak_bot import TranspeakBot

class Kick(commands.Cog):
    kick_msg_channel: discord.TextChannel | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    @staticmethod
    def kick_embed(user: discord.User, issuer: discord.User | discord.Member | None, reason: str, timestamp: datetime.datetime) -> discord.Embed:
        embed_title = ":recycle: **Kick issued**"
        embed_colour = discord.Colour.blue()

        issuer_name: str
        issuer_icon_url: str | None

        if issuer is not None:
            issuer_name = f"{issuer.display_name} ({issuer.id})"
            issuer_icon_url = issuer.display_avatar.url

        else:
            issuer_name = "Unknown"
            issuer_icon_url = None

        kick_embed = discord.Embed(
            title = embed_title,
            colour = embed_colour,
            timestamp = timestamp
        )

        kick_embed.set_footer(text = issuer_name, icon_url = issuer_icon_url)
        kick_embed.set_author(name = f"{user.display_name} ({user.id})", icon_url = user.display_avatar.url)
        kick_embed.add_field(name = "Reason", value = reason)

        return kick_embed

    async def post_kick_message(self, kick_embed: discord.Embed) -> None:
        channel = self.get_kick_message_channel()

        if channel is None: return

        await channel.send(embed=kick_embed)


    def get_kick_message_channel(self) -> discord.TextChannel:
        if self.kick_msg_channel is not None: return self.kick_msg_channel

        kick_msg_channel_id = self.bot.config["ch_id"]["#bans-warnings"]
        kick_msg_channel_ = self.bot.get_channel(kick_msg_channel_id)

        if not isinstance(kick_msg_channel_, discord.TextChannel):
            raise ValueError("Could not find #bans-warnings from config ID")

        self.kick_msg_channel = kick_msg_channel_

        return kick_msg_channel_

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def kick(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, reason: str) -> None:
        await interaction.response.defer(thinking=True)

        if isinstance(user, discord.Member) and has_permission(user, Level.STAFF):
            await interaction.followup.send("You can't kick a staff member")
            return

        timestamp = datetime.datetime.now(tz=datetime.timezone.utc)
        issuer = interaction.user
        kick_embed = self.kick_embed(user, issuer, reason, timestamp)

        try:
            await user.kick(reason = f"Kicked by {issuer.display_name} ({issuer.id}), reason: {reason}")

        except Exception as e:
            print(e)
            await interaction.followup.send("Something went wrong. It may be that the user is not a member of the server.")
            return

        await self.post_kick_message(kick_embed)
        await interaction.followup.send(f"Kicked {user.display_name}")

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Kick(bot))