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

from urllib.parse import quote_plus

import discord
from discord import app_commands
from discord.ext import commands

from shared.database import data
from shared.database.UserDAO import UserDAO
from shared.database.WarnDAO import WarnDAO
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import format_time, require_server, get_week
from shared.utils.permissions import permission_check, Level, has_permission


class UserGroup(commands.GroupCog, group_name = "user"):

    def __init__(self, bot: TranspeakBot):
        super().__init__()
        self.bot = bot

    @staticmethod
    async def build_info_embed(server: discord.Guild, user: discord.User | discord.Member, db_data: data.User | None, msg_count_week: int, msg_count_week_previous: int, wl: str | None, sc: str | None, warns: list[data.Warn]) -> discord.Embed:
        embed_description = (f"{user.mention}\n"
                             f"**Created account:** {format_time(user.created_at, "f")}\n")
        if isinstance(user, discord.Member):
            embed_description += (f"**Joined server:** {format_time(user.joined_at, "f")}\n"
                                  f"**Status:** {user.status}\n")
        if db_data is not None:
            embed_description += (f"**Message count:** {db_data.message_count}\n"
                                  f"**Message count this week:** {msg_count_week}\n"
                                  f"**Message count last week:** {msg_count_week_previous}\n"
                                  f"**Under 18:** {db_data.under_18}\n"
                                  f"**Registration banned:** {db_data.reg_banned}\n")

        if isinstance(user, discord.User):
            try:
                await server.fetch_ban(user)
                banned = True
            except discord.NotFound:
                banned = False
            embed_description += f"**Banned:** {"Yes" if banned else "No"}\n"

        hard_warns = 0
        soft_warns = 0
        for warn in warns:
            if warn.warn_type == data.WarnType.Hard: hard_warns += 1
            if warn.warn_type == data.WarnType.Soft: soft_warns += 1

        embed_description += f"**Warns:** {hard_warns}\n"
        embed_description += f"**Soft warns:** {soft_warns}\n"

        embed = discord.Embed(
            title="User info",
            description=embed_description,
            colour=discord.Colour.green() if isinstance(user, discord.Member) else discord.Colour.red()
        )
        embed.set_author(name=f"{user.display_name} ({user.id})", icon_url=user.display_avatar.url)

        if isinstance(user, discord.Member):
            roles = [x.name for x in user.roles]
            embed.add_field(name="Roles", value=", ".join(roles), inline=False)

        if wl:
            embed.add_field(name="Watchlist", value=wl, inline=False)
        if sc:
            embed.add_field(name="Special Considerations", value=sc, inline=False)

        if db_data and db_data.last_message:
            embed.add_field(name="Last message", value=f"\"{db_data.last_message}\"", inline=False)

        return embed

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def info(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None) -> None:
        if user is None: user = interaction.user

        server = await require_server(interaction)
        if not server: return

        await interaction.response.defer(thinking=True)

        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            user_db_info = await user_dao.get_user_info(user.id)
            msg_count_week = await user_dao.get_message_count_week(user.id)
            msg_count_previous_week = await user_dao.get_message_count_week(user.id, get_week() - 1)
            wl = await user_dao.get_watchlist(user.id)
            sc = await user_dao.get_special_considerations(user.id)
            warn_dao = WarnDAO(session)
            user_warns = await warn_dao.get_warns(user.id)

        embed = await self.build_info_embed(server, user, user_db_info, msg_count_week, msg_count_previous_week, wl, sc, user_warns)

        await interaction.followup.send(embed=embed)

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def set_watchlist(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, wl: str) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.set_watchlist(user.id, wl)
        await interaction.response.send_message("Watchlist set.")

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def set_special_considerations(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, sc: str) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.set_special_considerations(user.id, sc)
        await interaction.response.send_message("Special considerations set.")

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def reg_ban(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.reg_ban(user.id)
        await interaction.response.send_message("User has been banned from self-registration.")

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def un_reg_ban(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.un_reg_ban(user.id)
        await interaction.response.send_message("User is no longer registration banned.")
        
    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def set_bio(self, interaction:discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None= None, bio: str | None= None) -> None :
        await require_server(interaction)
        interaction_user = interaction.user
        if user is not None and not has_permission(interaction_user, Level.STAFF):
            await interaction.response.send_message("You do not have permission to set the bio of other users.")
            return
        if user is None: user = interaction_user
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.set_bio(user.id, bio)
        await interaction.response.send_message("Bio updated.")
        #putting this in in case a mod wants to change a bio that breaks rules or something? can remove if needed

    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def get_bio(self, interaction:discord.Interaction[TranspeakBot], user:discord.User | discord.Member | None = None) -> None:
        interaction_user = interaction.user
        if user is None: user = interaction_user
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            bioMessage = await user_dao.get_bio(user.id)
            if bioMessage is None:
                await interaction.response.send_message(f"{user.display_name} has no bio set.")
                return
            await interaction.response.send_message(f"__{user.display_name}'s bio:__ \n" + bioMessage )
    
    @app_commands.command()
    @permission_check(Level.STAFF)
    async def set_under_18(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, under_18: bool) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            await user_dao.set_user_over_18(user.id, under_18)
        await interaction.response.send_message("User under 18 value set.")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            _ = await user_dao.update_user(member.id, active=True)
        await self.log_member_join(member)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        message_count: int
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            _ = await user_dao.update_user(member.id, active=False)
            member_info = await user_dao.get_user_info(member.id)
            message_count = member_info.message_count if member_info else 0
        await self.log_member_leave(member, message_count)


    async def catch_up_membership(self) -> None:
        actives: set[int] = set()
        for guild in self.bot.guilds:
            for member in guild.members:
                actives.add(member.id)

        db_actives: set[int]
        db_inactives: set[int]
        async with self.bot.database.get_session() as session:
            user_dao = UserDAO(session)
            db_actives = await user_dao.get_all_ids_by_active(True)
            db_inactives = await user_dao.get_all_ids_by_active(False)
            await user_dao.bulk_set_active(db_actives - actives, False)
            await user_dao.bulk_set_active(actives & db_inactives, True)

    async def log_member_join(self, member: discord.Member) -> None:
        embed: discord.Embed = discord.Embed(
            description=f"**{member.mention} ({member.name}) joined the server**\n",
            colour=discord.Colour.green(),
        ).set_thumbnail(
            url=member.display_avatar
        ).add_field(
            name="ID", value=member.id
        ).add_field(
            name="Created", value=f"{discord.utils.format_dt(member.created_at)} ({discord.utils.format_dt(member.created_at, style="R")})"
        ).add_field(
            name="",
            inline=False,
            value=f"[Avatar]({member.display_avatar}) | "
                + f"[Reverse](https://imgops.com/{member.display_avatar}) | "
                + f"[Search](https://google.com/search?q={quote_plus(member.display_name)}&udm=14)",
        )

        channel = self.bot.get_channel(
            int(self.bot.config["ch_id"][self.bot.config["logging_channels"]["join_leave"]])
        )
        if not isinstance(channel, discord.channel.TextChannel):
            raise ConfigError("logging_channels.join_leave does not exist or is not messageable")
        _ = await channel.send(embed=embed)

    async def log_member_leave(self, member: discord.Member, message_count: int) -> None:
        embed: discord.Embed = discord.Embed(
            description=f"**{member.display_name} ({member.name}) left the server**\n",
            colour=discord.Colour.red(),
        ).set_thumbnail(
            url=member.display_avatar
        ).add_field(
            name="ID", value=member.id
        )

        joined_at = member.joined_at
        if joined_at: embed = embed.add_field(
            name="Joined", value=f"{discord.utils.format_dt(joined_at)} ({discord.utils.format_dt(joined_at, style="R")})"
        )

        embed = embed.add_field(
            name="Messages", value=message_count
        ).add_field(
            name="",
            inline=False,
            value=f"[Avatar]({member.display_avatar}) | "
                + f"[Reverse](https://imgops.com/{member.display_avatar}) | "
                + f"[Search](https://google.com/search?q={quote_plus(member.display_name)}&udm=14)",
        )

        channel = self.bot.get_channel(
            int(self.bot.config["ch_id"][self.bot.config["logging_channels"]["join_leave"]])
        )
        if not isinstance(channel, discord.channel.TextChannel):
            raise ConfigError("logging_channels.join_leave does not exist or is not messageable")
        _ = await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        await self.catch_up_membership()

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(UserGroup(bot))
