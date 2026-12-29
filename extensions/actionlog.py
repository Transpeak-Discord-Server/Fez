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
from shared.utils.errors import ConfigError, SendUserError
from shared.utils.misc import get_member_or_user, require_server

from datetime import datetime

class NotActionMessage(SendUserError):
    def __init__(self, *args: object):
        self.user_message = "That message does not appear to be an action I can log!"

class ActionLog(commands.Cog):
    def __init__(self, bot: TranspeakBot):
        super().__init__()

        self.bot = bot

    # Get the #bans-warnings channel and return it
    def get_bans_warnings_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#bans-warnings"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ConfigError("Could not find #bans-warnings from config ID")

        return channel

    # Censor a user's name. Include either the three first or only the first character of the username depending on its length
    def censor_name(self, user_name: str) -> str:
        shown_characters: str = user_name[:3] if len(user_name) > 3 else user_name[:1]
        censored_name: str = shown_characters + "\\*" * 4

        return censored_name

    # Construct the action log embed
    def construct_embed(self, title: str, user_name: str, timestamp: str, reason: str, url: str, duration: datetime | None = None) -> discord.Embed:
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

        action_type = re.search(r'\b(Temporary Ban|Permanent Ban|Warning)\b', title)
        if action_type is None:
            raise NotActionMessage()

        embed.colour = colour_map[action_type.group()]

        embed.add_field(name="To", value=user_name, inline=True)
        embed.add_field(name="Time", value=timestamp, inline=True)
        embed.add_field(name="Rule Broken", value=reason, inline=False)

        if duration:
            embed.add_field(name="Duration", value=duration, inline=False)

        return embed

    # Get the log message from #bans-warnings
    async def get_action_message(self, interaction: discord.Interaction[TranspeakBot], message_id: int) -> discord.Message:
        bans_warnings = self.get_bans_warnings_channel()
        try:
            message = await bans_warnings.fetch_message(message_id)
            return message

        except (discord.errors.NotFound, discord.errors.HTTPException):
            raise SendUserError(f"Invalid message ID from {bans_warnings.mention}")

        except Exception as e:
            print(e)
            raise SendUserError()

    author_regex = r"^([^()]+) \(([0-9]+)\)$"

    # Command to post the action log submission. It posts a preview embed with two buttons (yes/no) for confirmation
    @app_commands.command()
    @permission_check(Level.LEAD)
    async def actionlog(self, interaction: discord.Interaction[TranspeakBot], message_id: str, reason: str, censor: bool) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)

        message = await self.get_action_message(interaction, int(message_id))

        if not message.embeds: raise NotActionMessage()
        action_embed = message.embeds[0]

        author = action_embed.author.name # John (12345678910111213)
        if author is None: raise NotActionMessage()

        author_components = re.match(self.author_regex, author)
        if author_components is None: raise NotActionMessage()

        user_id = int(author_components.group(2))
        server = await require_server(interaction)
        user = await get_member_or_user(server, self.bot, int(user_id))
        if user is None: raise SendUserError("Could not find user to log.")

        if action_embed.timestamp is None: raise NotActionMessage()
        timestamp = action_embed.timestamp.timestamp()

        title = action_embed.title
        if title is None: raise NotActionMessage()

        user_name = self.censor_name(user.name) if censor else user.name
        formatted_timestamp = f"<t:{int(timestamp)}:D>"
        url = message.jump_url

        embed = self.construct_embed(title, user_name, formatted_timestamp, reason, url)

        await interaction.followup.send(content="Previewing Action Log submission. Looks good? Click a button below.\n\n*Waiting 20 seconds for a response.*", embed=embed, view=ActionLogOptions(self.bot, embed, interaction), ephemeral=True)

# The UI view for the yes/no buttons
class ActionLogOptions(ui.View):
    def __init__(self, bot: TranspeakBot, embed: discord.Embed, interaction: discord.Interaction):
        super().__init__(timeout=20)

        self.bot = bot
        self.embed = embed
        self.interaction = interaction

    # Get the #action-log channel
    def get_action_log_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#action-log"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ConfigError("Could not find #action-log from config ID")

        return channel

    # When the view times out, edit the message and say the action log submission was cancelled
    async def on_timeout(self) -> None:
        response = await self.interaction.original_response()
        if "Submitted to" in response.content or response.content == "Cancelled Action Log submission.": return
        await self.interaction.edit_original_response(content="Timed out. Action Log submission cancelled.", embed=None, view=None)

    # The yes button. Send the embed to #action-log
    @ui.button(label="Yes", style=discord.ButtonStyle.green)
    async def answer_yes(self, interaction: discord.Interaction[TranspeakBot], button: ui.Button) -> None:
        action_log = self.get_action_log_channel()

        await action_log.send(embed=self.embed)
        await interaction.response.edit_message(content=f"Submitted to {action_log.mention}", embed=None, view=None)

    # The no button. Cancel the action log submission and edit the message
    @ui.button(label="No", style=discord.ButtonStyle.red)
    async def answer_no(self, interaction: discord.Interaction[TranspeakBot], button: ui.Button) -> None:
        await interaction.response.edit_message(content="Cancelled Action Log submission.", embed=None, view=None)

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(ActionLog(bot))