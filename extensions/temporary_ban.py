from typing import Any

import discord
from discord import app_commands
from discord.ext import commands, tasks

from shared.database import data
from shared.database.BanDAO import BanDAO
from shared.database.EventDAO import EventDAO
from shared.database.data import EventType
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import duration_to_datetime, get_member_or_user, require_server
from shared.utils.permissions import has_permission, Level, permission_check


class TempBan(commands.Cog):

    ban_msg_channel: discord.TextChannel | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot
        self.check_temp_ban_expiry.start()

    # soon to be replaced by a separate PR (that's why it's just a copy paste of what's in the ban extension lol)
    async def get_ban_embed(self, server: discord.Guild, ban_data: data.Ban) -> discord.Embed:
        ban_title: str
        colour: discord.Colour
        if ban_data.ban_type == data.BanType.Permanent:
            ban_title = ":b: Permanent Ban issued"
            colour = discord.Colour.red()
        elif ban_data.ban_type == data.BanType.Temporary:
            ban_title = ":regional_indicator_b: Temporary Ban issued"
            colour = discord.Colour.orange()
        elif ban_data.ban_type == data.BanType.VC:
            ban_title = ":mute: VC Ban issued"
            colour = discord.Colour.blurple()
        else:
            ban_title = ":mute: :bear: VC Soft Ban issued"
            colour = discord.Colour.blurple()

        ban_user = await get_member_or_user(server, self.bot, ban_data.user_id)
        ban_user_str = "Unknown" if not ban_user else f'{ban_user.display_name} ({ban_user.id})'
        ban_user_icon = None if not ban_user else ban_user.display_avatar.url

        ban_issuer = await get_member_or_user(server, self.bot, ban_data.issuer_id)
        ban_issuer_str = "Unknown" if not ban_issuer else f'{ban_issuer.display_name} ({ban_issuer.id})'
        ban_issuer_icon = None if not ban_issuer else ban_issuer.display_avatar.url

        ban_embed = discord.Embed(
            title=ban_title,
            colour=colour,
            timestamp=ban_data.timestamp
        )
        ban_embed.add_field(name="Reason", value=ban_data.reason)
        ban_embed.add_field(name="Ban ID", value=ban_data.ban_id)
        ban_embed.set_author(name=ban_user_str, icon_url=ban_user_icon)
        ban_embed.set_footer(text=ban_issuer_str, icon_url=ban_issuer_icon)

        return ban_embed

    def get_ban_message_channel(self) -> discord.TextChannel:
        if self.ban_msg_channel is not None: return self.ban_msg_channel
        ban_msg_channel_id = self.bot.config['ch_id']['#bans-warnings']
        ban_msg_channel_ = self.bot.get_channel(ban_msg_channel_id)
        if not isinstance(ban_msg_channel_, discord.TextChannel):
            raise ValueError("Could not find #bans-warnings from config ID")
        self.ban_msg_channel = ban_msg_channel_
        return ban_msg_channel_


    async def send_ban_message(self, server: discord.Guild, ban_data: data.Ban) -> None:
        ban_embed = await self.get_ban_embed(server, ban_data)
        channel = self.get_ban_message_channel()
        await channel.send(embed=ban_embed)

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def tempban(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, duration: str, reason: str) -> None:

        server = await require_server(interaction)

        await interaction.response.defer(thinking=True)

        if isinstance(user, discord.Member) and has_permission(user, Level.STAFF):
            await interaction.followup.send("No.")
            return

        unban_time = duration_to_datetime(duration)
        if unban_time is None:
            await interaction.followup.send("Could not parse duration argument.")
            return

        unban_event = {
            "user_id": user.id
        }

        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            ban_dao = BanDAO(session)
            ban_info = await ban_dao.add_ban(user.id, reason, interaction.user.id, data.BanType.Temporary)
            await event_dao.add_event(unban_time, EventType.TempBanExpiry, unban_event)

        await self.send_ban_message(server, ban_info)
        ban_embed = await self.get_ban_embed(server, ban_info)

        await server.ban(user, reason=f"Temporarily banned by {interaction.user.display_name} ({interaction.user.id}) (expires {unban_time})")
        await interaction.followup.send(f"{user.display_name} ({user.id}) has been temporarily banned.\nTheir ban will expire: {unban_time}", embed=ban_embed)


    @tasks.loop(hours=1)
    async def check_temp_ban_expiry(self) -> None:
        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            expired_bans = await event_dao.get_past_events(data.EventType.TempBanExpiry)

        log_channel = self.bot.get_channel(self.bot.config['ch_id']['#staff-mod-logs'])
        if not isinstance(log_channel, discord.TextChannel):
            raise ConfigError("Could not get #staff-mod-logs from bot config")

        transpeak = self.bot.get_guild(self.bot.config['server_id'])
        if transpeak is None:
            raise ConfigError("Could not get Transpeak from bot config")

        for ban in expired_bans:
            user_id = int(ban.data["user_id"])
            user: Any = await get_member_or_user(transpeak, self.bot, user_id)
            if not user:
                user = discord.Object(id=user_id)
            try:
                await transpeak.unban(user)
                await log_channel.send(f"{user.id}'s temporary ban has expired, and they have been unbanned.")
            except discord.NotFound:
                await log_channel.send(f"{user.id}'s temporary ban has expired, but they are already unbanned.")
            async with self.bot.database.get_session() as session:
                event_dao = EventDAO(session)
                await event_dao.delete_event(ban.id)

    @check_temp_ban_expiry.before_loop
    async def before_check_loop(self) -> None:
        await self.bot.wait_until_ready()

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(TempBan(bot))
