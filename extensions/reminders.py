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
import re

import discord
from discord import app_commands, TextChannel, Thread, VoiceChannel
from discord.ext import commands, tasks

from shared.database.EventDAO import EventDAO
from shared.database.data import EventType
from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import require_server, format_time
from shared.utils.permissions import permission_check, Level, has_permission


class Reminder(commands.Cog):

    duration_regex = r"^(?:(\d+)y)?(?:(\d+)mo)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$"
    staff_alert: discord.Role | None = None

    def __init__(self, bot: TranspeakBot):
        self.bot = bot
        self.check_reminders.start()

    def get_fire_time(self, duration: str) -> datetime.datetime | None:
        match = re.match(self.duration_regex, duration)
        if match is None: return None

        matches = match.groups(0)

        years = datetime.timedelta(days=int(matches[0]) * 365)
        months = datetime.timedelta(days=int(matches[1]) * 28)
        days = datetime.timedelta(days=int(matches[2]))
        hours = datetime.timedelta(hours=int(matches[3]))
        minutes = datetime.timedelta(minutes=int(matches[4]))
        seconds = datetime.timedelta(seconds=int(matches[5]))

        total_time = years + months + days + hours + minutes + seconds
        fire_time = datetime.datetime.now(tz=datetime.timezone.utc) + total_time

        return fire_time

    @app_commands.command()
    @app_commands.describe(duration='How long until the reminder should fire. Format: `<n>y<n>mo<n>d<n>h<n>m<n>s`, example: `2y3mo4h2s`')
    @permission_check(Level.REGISTERED)
    async def remindme(self, interaction: discord.Interaction[TranspeakBot], duration: str, text: str) -> None:

        await interaction.response.defer(thinking=True)

        channel = interaction.channel
        if channel is None:
            await interaction.followup.send("I can't send reminders here!")
            return

        fire_time = self.get_fire_time(duration)
        if fire_time is None:
            await interaction.followup.send("Invalid reminder duration.")
            return

        event_dict = {
            "reminder_text": text,
            "user_id": interaction.user.id,
            "channel_id": channel.id
        }

        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            await event_dao.add_event(fire_time, EventType.Reminder, event_dict)

        await interaction.followup.send("Reminder set!")

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def remindstaff(self, interaction: discord.Interaction[TranspeakBot], duration: str, text: str) -> None:
        await interaction.response.defer(thinking=True)

        channel = interaction.channel
        if channel is None:
            await interaction.followup.send("I can't send reminders here!")
            return

        fire_time = self.get_fire_time(duration)
        if fire_time is None:
            await interaction.followup.send("Invalid reminder duration.")
            return

        event_dict = {
            "reminder_text": text,
            "channel_id": channel.id
        }

        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            await event_dao.add_event(fire_time, EventType.StaffReminder, event_dict)

        await interaction.followup.send("Reminder set!")

    ### under sub-command /reminders

    reminders = app_commands.Group(name="reminders", description="Commands relating to reminders")

    @reminders.command()
    async def list(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member | None = None) -> None:
        await require_server(interaction)
        issuer = interaction.user
        assert isinstance(issuer, discord.Member)

        await interaction.response.defer()

        if user is None: user = issuer
        assert user is not None

        if user != interaction.user and not has_permission(issuer, Level.STAFF):
            await interaction.followup.send("You do not have permission to view other users' reminders!")
            return

        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            reminders = await event_dao.get_events_with_dict_vals({"user_id": user.id}, event_type=EventType.Reminder)
            reminders.extend((await event_dao.get_events_with_dict_vals({"user_id": str(user.id)}, event_type=EventType.Reminder)))

        embed_text = ""
        for reminder in reminders:
            embed_text += f"{format_time(reminder.fire_time, "f")} - \"{reminder.data['reminder_text']}\"\n"

        if embed_text == "":
            await interaction.followup.send("This user does not have any reminders set.")
            return

        embed = discord.Embed(description=embed_text)

        await interaction.followup.send(f"Reminders for {user.mention}:", embed=embed)

    ### Related to reminder loop

    def get_staff_alert(self) -> discord.Role:
        if self.staff_alert is not None: return self.staff_alert

        transpeak = self.bot.get_guild(self.bot.config['server_id'])
        if transpeak is None: raise ConfigError("Could not get Transpeak from ID")
        _staff_alert = transpeak.get_role(self.bot.config['rl_id']['staff-alert'])
        if _staff_alert is None: raise ConfigError("Could not get staff alert from ID")

        self.staff_alert = _staff_alert
        return _staff_alert

    async def send_reminder(self, mention_id: int, channel_id: int, text: str, *, staff: bool = False) -> None:
        channel = self.bot.get_channel(channel_id)

        user: discord.User | discord.Role | None
        if staff: user = self.get_staff_alert()
        else: user = self.bot.get_user(mention_id)

        if not isinstance(channel, TextChannel | Thread | VoiceChannel) or user is None:
            bot_dev_channel = self.bot.get_channel(self.bot.config['ch_id']['#bot-dev'])
            if not isinstance(bot_dev_channel, TextChannel): raise ConfigError("Could not find bot dev channel")
            await bot_dev_channel.send(
                f"Could not find channel or user for reminder for {mention_id} in {channel_id}")
            return

        text_embed = discord.Embed(description=text)
        await channel.send(f"{user.mention}, a reminder for you:", embed=text_embed)

    @tasks.loop(seconds=10)
    async def check_reminders(self) -> None:
        async with self.bot.database.get_session() as session:
            event_dao = EventDAO(session)
            reminder =  await event_dao.get_and_delete_past_event(EventType.Reminder)
            staff_reminder = await event_dao.get_and_delete_past_event(EventType.StaffReminder)

        if reminder is not None:
            await self.send_reminder(int(reminder.data["user_id"]), int(reminder.data["channel_id"]), reminder.data["reminder_text"])
        if staff_reminder is not None:
            await self.send_reminder(0, int(staff_reminder.data["channel_id"]), staff_reminder.data["reminder_text"], staff=True)

    @check_reminders.before_loop
    async def before_check_loop(self) -> None:
        await self.bot.wait_until_ready()

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Reminder(bot))