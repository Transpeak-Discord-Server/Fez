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

import datetime

import discord
from discord import app_commands, ForumChannel
from discord.ext import commands

from shared.database import data
from shared.database.MessageCountDAO import MessageCountDAO
from shared.database.UserDAO import UserDAO
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import require_server, get_member_or_user
from shared.utils.permissions import permission_check, Level, has_permission

class MessageCount(commands.GroupCog):

    bot: TranspeakBot
    ignore_messages_role: discord.Role | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def get(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None = None) -> None:
        await require_server(interaction)

        interaction_user = interaction.user
        if isinstance(interaction_user, discord.User):
            await interaction.response.send_message("Something went wrong. Please try again.")
            return None

        if user is not None and not has_permission(interaction_user, Level.STAFF):
            await interaction.response.send_message("You do not have permission to get the message counts of other users.")
            return None

        if user is None: user = interaction_user

        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            user_info = await user_dao.get_user_info(user.id)

        if user_info is None:
            await interaction.response.send_message("User has no message count.")
            return None

        await interaction.response.send_message(f"**{user.display_name}'s message count:** {user_info.message_count:,}")
        return None

    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def week(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None = None) -> None:
        await require_server(interaction)

        interaction_user = interaction.user
        if isinstance(interaction_user, discord.User):
            await interaction.response.send_message("Something went wrong. Please try again.")
            return None

        if user is not None and not has_permission(interaction_user, Level.STAFF):
            await interaction.response.send_message("You do not have permission to get the message counts of other users.")
            return None

        if user is None: user = interaction_user

        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            user_info = await user_dao.get_message_count_week(user.id)

        await interaction.response.send_message(f"**{user.display_name}'s message count for this week:** {user_info:,}")
        return None

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def set(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, count: int) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.set_message_count(user.id, count)
        await interaction.response.send_message(f"{user.display_name}'s message count set to {count:,}")

    def get_ignore_messages_role(self, server: discord.Guild) -> discord.Role:
        if self.ignore_messages_role is not None:
            return self.ignore_messages_role
        ignore_messages_role = server.get_role(self.bot.config['rl_id']['ignore-messages'])
        if ignore_messages_role is None:
            raise ConfigError("Could not find ignore-messages role")
        self.ignore_messages_role = ignore_messages_role
        return ignore_messages_role

    @app_commands.command()
    @app_commands.describe(historic='Include users who are not in the server')
    @permission_check(Level.REGISTERED)
    async def top_10(self, interaction: discord.Interaction[TranspeakBot], historic: bool = False) -> None:
        server = await require_server(interaction)

        await interaction.response.defer(thinking=True)

        async with self.bot.database.get_session() as session:
            msg_count_dao = MessageCountDAO(session)
            top_10_users = await msg_count_dao.get_top_10(historic)

        top_10_msg = f"**{"Historic " if historic else ""}Top 10 users by message count:**\n"

        for x, user_data in enumerate(top_10_users):
            user = await get_member_or_user(server, self.bot, user_data.id)
            if not user: user_name = "Unknown"
            else: user_name = user.display_name
            if user == interaction.user:
                its_you = " **<--- You**"
            else:
                its_you = ""
            top_10_msg += f"**{x + 1}.** {user_name} - {user_data.message_count:,}{its_you}\n"

        await interaction.followup.send(top_10_msg)

    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def top_10_week(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        server = await require_server(interaction)

        await interaction.response.defer(thinking=True)

        async with self.bot.database.get_session() as session:
            msg_count_dao = MessageCountDAO(session)
            top_10_users = await msg_count_dao.get_top_10_week()

        top_10_msg = f"**Top 10 users by message count this week:**\n"

        for x, user_data in enumerate(top_10_users):
            user = await get_member_or_user(server, self.bot, user_data.user_id)
            if not user:
                user_name = "Unknown"
            else:
                user_name = user.display_name
            if user == interaction.user: its_you = " **<--- You**"
            else: its_you = ""
            top_10_msg += f"**{x + 1}.** {user_name} - {user_data.count:,}{its_you}\n"

        await interaction.followup.send(top_10_msg)

    @app_commands.command()
    @app_commands.describe(historic='Include users who are not in the server')
    @permission_check(Level.REGISTERED)
    async def rank(self, interaction: discord.Interaction[TranspeakBot], user: discord.Member | None = None, historic: bool = False) -> None:
        _ = await interaction.response.defer(thinking=True)

        interaction_user = interaction.user
        if isinstance(interaction_user, discord.User):
            await interaction.followup.send("Something went wrong. Please try again.")
            return

        if user is not None and user.id != interaction_user.id and not has_permission(interaction_user, Level.STAFF):
            await interaction.followup.send("You do not have permission to get the rank of other users.")
            return

        if user is None: user = interaction_user

        async with self.bot.database.get_session() as session:
            msg_count_dao = MessageCountDAO(session)
            rank = await msg_count_dao.get_rank(user.id, historic)

        await interaction.followup.send(f"**{"Historically " if historic else ""}{user.display_name} is rank**: {rank}")


    async def check_verified(self, server: discord.Guild, message: discord.Message, user_info: data.User) -> None:
        new_role = server.get_role(self.bot.config['rl_id']['new'])
        regular_role = server.get_role(self.bot.config['rl_id']['regular'])

        if new_role is None or regular_role is None: return

        author = message.author
        if isinstance(author, discord.Member) and author.joined_at is not None and new_role in author.roles:
            time_since_join = datetime.datetime.now(tz=datetime.timezone.utc) - author.joined_at
            if user_info.message_count >= 500 and time_since_join > datetime.timedelta(days=1):
                await author.remove_roles(new_role)
                await author.add_roles(regular_role)
                await message.reply("You are now verified and can opt in to regular-only channels.")

    async def update_message_count(self, channel: discord.TextChannel | discord.VoiceChannel | discord.StageChannel | discord.Thread, server: discord.Guild, author: discord.User | discord.Member) -> bool:
        for ignored_channel in self.bot.config['ignored_channels']:
            if self.bot.config['ch_id'][ignored_channel] == channel.id:
                return False

        permission_channel: discord.TextChannel | discord.VoiceChannel | discord.StageChannel | ForumChannel
        if isinstance(channel, discord.Thread):
            permission_channel_ = channel.parent
            if permission_channel_ is None: return False
            permission_channel = permission_channel_
        else:
            permission_channel = channel

        ignore_messages_role = self.get_ignore_messages_role(server)
        ignore_overwrites = permission_channel.overwrites_for(ignore_messages_role)
        if not ignore_overwrites.is_empty(): return False

        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.increment_message_count(author.id)

        return True

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        server = message.guild
        if server is None: return

        channel = message.channel
        if isinstance(channel, discord.DMChannel | discord.GroupChannel | discord.PartialMessageable): return

        if message.author.bot:
            return

        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            user_info = await user_dao.set_last_message(message.author.id, message.content)

        count_updated = await self.update_message_count(channel, server, message.author)
        new_msg_count = user_info.message_count + 1 if count_updated else user_info.message_count

        await self.check_verified(server, message, user_info)

        if count_updated and new_msg_count % 1000 == 0 and isinstance(channel, discord.TextChannel | discord.VoiceChannel):
            await channel.send(f"**:trophy: {message.author.display_name} has reached {user_info.message_count:,} messages!**")



async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(MessageCount(bot))
