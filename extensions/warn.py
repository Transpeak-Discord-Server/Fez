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
from discord import app_commands
from discord.ext import commands
from sqlalchemy.exc import NoResultFound

from shared.database.WarnDAO import WarnDAO
from shared.database.data import WarnType
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import get_member_or_user, require_server, send_split_message_embeds
from shared.utils.permissions import permission_check, Level


class Warn(commands.Cog):

    warn_msg_channel: discord.TextChannel | None = None
    staff_warn_msg_channel: discord.TextChannel | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    @staticmethod
    def warn_embed(warn_id: int, user: discord.User | discord.Member, issuer: discord.User | discord.Member | None, reason: str, timestamp: datetime.datetime, warn_type: WarnType, small: bool = False) -> discord.Embed:

        embed_title: str
        embed_colour: discord.Colour

        if warn_type == WarnType.Hard:
            embed_title = ":warning: **Hard Warning issued**"
            embed_colour = discord.Colour.orange()
        elif warn_type == WarnType.Soft:
            embed_title = ":bear::warning: **Soft Warning issued**"
            embed_colour = discord.Colour.orange()
        else:
            embed_title = ":logo_transpeak::warning: **Staff Warning issued**"
            embed_colour = discord.Colour.orange()

        issuer_name: str
        issuer_icon_url: str | None
        if issuer is not None:
            issuer_name = f"{issuer.display_name} ({issuer.id})"
            issuer_icon_url = issuer.display_avatar.url
        else:
            issuer_name = "Unknown"
            issuer_icon_url = None

        warn_embed = discord.Embed(
            title=embed_title if not small else None,
            description=embed_title if small else None,
            colour=embed_colour,
            timestamp=timestamp
        )
        if not small:
            warn_embed.add_field(name="Reason", value=reason)
            warn_embed.add_field(name="Warn ID", value=warn_id)
        if small:
            warn_embed.description += (f"\n**Reason:** {reason}\n"  # type: ignore[operator] 
                                      f"**Warn ID:** {warn_id}")
        warn_embed.set_footer(text=issuer_name, icon_url=issuer_icon_url)
        if not small:
            warn_embed.set_author(name=f"{user.display_name} ({user.id})", icon_url=user.display_avatar.url)
        return warn_embed

    def get_staff_warn_channel(self) -> discord.TextChannel:
        if self.staff_warn_msg_channel is not None: return self.staff_warn_msg_channel

        staff_warn_msg_channel_id = self.bot.config['ch_id']['#staff-warnings']
        staff_warn_msg_channel_ = self.bot.get_channel(staff_warn_msg_channel_id)
        if not isinstance(staff_warn_msg_channel_, discord.TextChannel):
            raise ConfigError("Could not find #staff-warnings from config ID")

        self.staff_warn_msg_channel = staff_warn_msg_channel_
        return staff_warn_msg_channel_

    def get_warn_message_channel(self, warn_type: WarnType) -> discord.TextChannel:
        if warn_type == WarnType.Staff: return self.get_staff_warn_channel()
        if self.warn_msg_channel is not None: return self.warn_msg_channel

        warn_msg_channel_id = self.bot.config['ch_id']['#bans-warnings']
        warn_msg_channel_ = self.bot.get_channel(warn_msg_channel_id)
        if not isinstance(warn_msg_channel_, discord.TextChannel):
            raise ConfigError("Could not find #bans-warnings from config ID")

        self.warn_msg_channel = warn_msg_channel_
        return warn_msg_channel_

    async def post_warn_message(self, embed: discord.Embed, warn_type: WarnType) -> None:
        channel = self.get_warn_message_channel(warn_type)
        await channel.send(embed=embed)

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def warn(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, reason: str) -> None:

        await interaction.response.defer(thinking=True)

        timestamp = datetime.datetime.now(tz=datetime.timezone.utc)
        issuer = interaction.user

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warn = await warn_dao.add_warn(user.id, reason, issuer.id, timestamp, WarnType.Hard)

        warn_embed = self.warn_embed(warn.warn_id, user, issuer, reason, timestamp, WarnType.Hard)
        await self.post_warn_message(warn_embed, WarnType.Hard)

        await interaction.followup.send(f"Warning issued to {user.display_name}.", embed=warn_embed)

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def softwarn(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, reason: str) -> None:

        await interaction.response.defer(thinking=True)

        timestamp = datetime.datetime.now(tz=datetime.timezone.utc)
        issuer = interaction.user

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warn = await warn_dao.add_warn(user.id, reason, issuer.id, timestamp, WarnType.Soft)

        warn_embed = self.warn_embed(warn.warn_id, user, issuer, reason, timestamp, WarnType.Soft)
        await self.post_warn_message(warn_embed, WarnType.Soft)

        await interaction.followup.send(f"Soft warning issued to {user.display_name}.", embed=warn_embed)

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def staffwarn(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, reason: str) -> None:

        await interaction.response.defer(thinking=True)

        timestamp = datetime.datetime.now(tz=datetime.timezone.utc)
        issuer = interaction.user

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warn = await warn_dao.add_warn(user.id, reason, issuer.id, timestamp, WarnType.Staff)

        warn_embed = self.warn_embed(warn.warn_id, user, issuer, reason, timestamp, WarnType.Staff)
        await self.post_warn_message(warn_embed, WarnType.Staff)

        await interaction.followup.send(f"Staff warning issued to {user.display_name}.", embed=warn_embed)

    ### Commands below start with /warns

    warns = app_commands.Group(name="warns", description="Commands relating to warns (not including /warn, /softwarn, or /staffwarn)")

    @warns.command()
    @permission_check(Level.STAFF)
    async def get(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None = None) -> None:
        server = await require_server(interaction)
        if user is None:
            user = interaction.user

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warns = await warn_dao.get_warns(user.id)

        if len(warns) == 0:
            await interaction.response.send_message("This user has no warnings.")
            return

        await interaction.response.send_message("Sending...")

        hard_warn_embeds: list[discord.Embed] = []
        soft_warn_embeds: list[discord.Embed] = []
        for warn in warns:
            if warn.warn_type == WarnType.Staff: continue
            warn_issuer = await get_member_or_user(server, self.bot, warn.issuer_id)
            embed = self.warn_embed(warn.warn_id, user, warn_issuer, warn.reason, warn.timestamp, warn.warn_type, True)
            if warn.warn_type == WarnType.Hard:
                hard_warn_embeds.append(embed)
            elif warn.warn_type == WarnType.Soft:
                soft_warn_embeds.append(embed)

        channel = interaction.channel
        if not isinstance(channel, discord.abc.Messageable):
            await interaction.response.send_message("Cannot send messages here")
            return

        await send_split_message_embeds(channel, f"Hard warnings for user: {user.display_name}", hard_warn_embeds)
        await send_split_message_embeds(channel, f"Soft warnings for user: {user.display_name}", soft_warn_embeds)

    @warns.command()
    @permission_check(Level.LEAD)
    async def get_staff(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None = None) -> None:
        server = await require_server(interaction)
        if user is None:
            user = interaction.user

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warns = await warn_dao.get_warns(user.id)

        if len(warns) == 0:
            await interaction.response.send_message("This user has no staff warnings.")
            return

        await interaction.response.send_message("Sending...")

        embeds: list[discord.Embed] = []
        for warn in warns:
            if warn.warn_type != WarnType.Staff: continue
            warn_issuer = await get_member_or_user(server, self.bot, warn.issuer_id)
            embed = self.warn_embed(warn.warn_id, user, warn_issuer, warn.reason, warn.timestamp, warn.warn_type, True)
            embeds.append(embed)

        channel = interaction.channel
        if not isinstance(channel, discord.abc.Messageable):
            await interaction.response.send_message("Cannot send messages here")
            return

        await send_split_message_embeds(channel, f"Staff warnings for user: {user.display_name}", embeds)


    @warns.command()
    @permission_check(Level.LEAD)
    async def edit(self, interaction: discord.Interaction[TranspeakBot], warn_id: int, reason: str | None = None, warn_type: str | None = None) -> None:
        if warn_type is not None and warn_type not in WarnType:
            await interaction.response.send_message("Warn type must be hard, soft, or staff!")

        async with self.bot.database.get_session() as session:
            warn_dao = WarnDAO(session)
            warn_type_enum = WarnType(warn_type) if warn_type is not None else None
            try:
                await warn_dao.edit_warn(warn_id, reason=reason, warn_type=warn_type_enum)
            except NoResultFound:
                await interaction.response.send_message("Could not find warning matching that ID.")

        await interaction.response.send_message("Warning edited.")

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Warn(bot))