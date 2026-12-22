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
import re

from discord import app_commands, ui
from discord.ext import commands

from shared.utils.permissions import permission_check, Level
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import get_member_or_user, require_server

from datetime import datetime

class ActionLog(commands.Cog):
    def __init__(self, bot: TranspeakBot):
        super().__init__()

        self.bot = bot

    def get_bans_warnings_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#bans-warnings"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ConfigError("Could not find #bans-warnings from config ID")

        return channel

    def censor_name(self, user_name: str) -> str:
        shown_characters: str = user_name[:3] if len(user_name) > 3 else user_name[:1]
        censored_name: str = shown_characters + "\\*" * 4

        return censored_name

    def construct_embed(self, title: str, user_name: str, timestamp: datetime, reason: str, url: str, duration: datetime = None) -> discord.Embed:
        embed = discord.Embed(
            title=title,
            description='',
            url=url
        )
        colour_map = {
            'Warning': 0xf0b65b,
            'Permanent Ban': 0xcf3a3a,
            'Temporary Ban': 0xd6712f
        }
        embed.colour = colour_map[re.search(r'\b(Temporary Ban|Permanent Ban|Warning)\b', title).group()]

        embed.add_field(name="To", value=user_name, inline=True)
        embed.add_field(name="Time", value=timestamp, inline=True)
        embed.add_field(name="Rule Broken", value=reason, inline=False)

        if duration:
            embed.add_field(name="Duration", value=duration, inline=False)

        return embed

    async def get_action_message(self, interaction: discord.Interaction[TranspeakBot], message_id: int) -> discord.Message:
        try:
            bans_warnings = self.get_bans_warnings_channel()
            message = await bans_warnings.fetch_message(message_id)

            return message

        except (discord.errors.NotFound, discord.errors.HTTPException):
            await interaction.followup.send(f"Invalid message ID from {bans_warnings.mention}")
            return

        except Exception as e:
            print(e)
            await interaction.followup.send("Something went wrong. Contact a bot admin for more information.")
            return

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def actionlog(self, interaction: discord.Interaction[TranspeakBot], message_id: str, reason: str, censor: bool) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)

        message = await self.get_action_message(interaction, int(message_id))
        action_embed = message.embeds[0]
        title = action_embed.title
        author = action_embed.author.name
        user_id = author.split(" ")[1]
        user_id = user_id.lstrip(user_id[0]).rstrip(user_id[-1])
        server = await require_server(interaction)
        user = await get_member_or_user(server, self.bot, int(user_id))
        user_name = self.censor_name(user.name) if censor else user.name
        url = message.jump_url
        timestamp = action_embed.timestamp.timestamp()
        formatted_timestamp = f"<t:{int(timestamp)}:D>"
        embed = self.construct_embed(title, user_name, formatted_timestamp, reason, url)

        await interaction.followup.send(content="Previewing Action Log submission. Looks good? Click a button below.\n\n*Waiting 20 seconds for a response.*", embed=embed, view=ActionLogOptions(self.bot, embed, interaction), ephemeral=True)

class ActionLogOptions(ui.View):
    def __init__(self, bot: TranspeakBot, embed: discord.Embed, interaction: discord.Interaction):
        super().__init__(timeout=20)

        self.bot = bot
        self.embed = embed
        self.interaction = interaction

    def get_action_log_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#action-log"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ConfigError("Could not find #action-log from config ID")

        return channel

    async def on_timeout(self) -> None:
        await self.interaction.edit_original_response(content="Timed out. Action Log submission cancelled.", embed=None, view=None)

    @ui.button(label="Yes", style=discord.ButtonStyle.green)
    async def answer_yes(self, interaction: discord.Interaction[TranspeakBot], button: ui.Button) -> None:
        action_log = self.get_action_log_channel()

        await action_log.send(embed=self.embed)
        await interaction.response.edit_message(content=f"Submitted to {action_log.mention}", embed=None, view=None)

    @ui.button(label="No", style=discord.ButtonStyle.red)
    async def answer_no(self, interaction: discord.Interaction[TranspeakBot], button: ui.Button) -> None:
        await interaction.response.edit_message(content="Cancelled Action Log submission.", embed=None, view=None)

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(ActionLog(bot))