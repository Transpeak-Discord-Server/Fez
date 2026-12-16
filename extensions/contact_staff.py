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

import dataclasses
import io
import textwrap
from datetime import datetime
from typing import Any

import discord
from discord import TextChannel, app_commands, DMChannel, Guild, Role, CategoryChannel
from discord.ext import commands

from shared.transpeak_bot import TranspeakBot
from shared.utils.errors import ConfigError
from shared.utils.misc import get_member_or_user
from shared.utils.permissions import permission_check, Level


@dataclasses.dataclass
class TicketMessageDetails:
    server: discord.Guild
    channel: TextChannel
    user: discord.User | discord.Member
    staff_member: discord.User | discord.Member
    message: str


class ContactStaff(commands.Cog):
    ticket_channels: list[TextChannel]
    server: Guild
    staff_role: Role
    bot_role: Role
    staff_alert_role: Role
    ticket_category: CategoryChannel
    ticket_log_channel: TextChannel

    def __init__(self, bot: TranspeakBot):
        self.bot = bot
        if self.app_command is not None:
            self.app_command.name = "modmail"

    async def cog_load(self) -> None:
        server = await self.bot.fetch_guild(self.bot.config['server_id'])
        if server is None:
            raise ConfigError("Could not find server from server_id in config")
        self.server = server

        staff_role = self.server.get_role(self.bot.config['rl_id']['staff'])
        bot_role = self.server.get_role(self.bot.config['rl_id']['/'])
        staff_alert_role = self.server.get_role(self.bot.config['rl_id']['staff-alert'])
        if staff_role is None or bot_role is None or staff_alert_role is None:
            raise ConfigError("Could not find roles from role ids in config")
        self.staff_role = staff_role
        self.bot_role = bot_role
        self.staff_alert_role = staff_alert_role

        tickets_category = await self.server.fetch_channel(self.bot.config['cat_id']['tickets'])
        if not isinstance(tickets_category, CategoryChannel):
            raise ConfigError("Could not find tickets category from id in config")
        self.ticket_category = tickets_category

        ticket_log_channel = await self.server.fetch_channel(self.bot.config['ch_id']['ticket-log'])
        if not isinstance(ticket_log_channel, TextChannel):
            raise ConfigError("Could not find ticket log channel from id in config")
        self.ticket_log_channel = ticket_log_channel

        self.ticket_channels = []

    async def load_ticket_channels(self) -> None:
        server = self.bot.get_guild(self.bot.config['server_id'])
        if server is None:
            raise ConfigError("Could not find server from server_id in config")
        self.server = server

        tickets_category = self.server.get_channel(self.bot.config['cat_id']['tickets'])
        if not isinstance(tickets_category, CategoryChannel):
            raise ConfigError("Could not find tickets category from id in config")
        self.ticket_category = tickets_category
        self.ticket_channels = tickets_category.text_channels

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command("contact-staff")

    async def get_user(self, server: discord.Guild, channel: TextChannel) -> discord.Member | discord.User | None:
        description = channel.topic
        if description is None: return None

        description_words = description.split(' ')
        if len(description_words) < 3: return None
        if not description_words[2].isdigit(): return None
        user_id = int(description_words[2])

        return await get_member_or_user(server, self.bot, user_id)

    async def create_modmail_ticket(self, user: discord.User | discord.Member, message: str) -> None:
        ticket_name = user.name
        channel = await self.server.create_text_channel(name=ticket_name, category=self.ticket_category,
                                                        topic=f"ModMail Ticket {user.id} (Please do not change this)")
        self.ticket_channels.append(channel)

        await channel.set_permissions(self.staff_role, view_channel=True, send_messages=True)
        await channel.set_permissions(self.bot_role, view_channel=True, send_messages=True, manage_channels=True)

        msg_embed = discord.Embed(
            title="New Ticket",
            description=message,
            colour=discord.Colour.green()
        )
        msg_embed.set_author(name=f"{user.name} ({user.id})",
                             icon_url=user.display_avatar.url)
        await channel.send(self.staff_alert_role.mention, embed=msg_embed)

        msg_sent_embed = discord.Embed(
            title="Message Sent",
            description=message,
            colour=discord.Colour.orange()
        )
        msg_sent_embed.set_author(name=user.name, icon_url=user.display_avatar.url)

        await user.send("You have opened a ticket, staff will be with you shortly in this DM channel!",
                                    embed=msg_sent_embed)

    @app_commands.command(name="open-ticket", description="Open a Modmail ticket with staff.")
    @app_commands.describe(message="Your initial message to staff")
    async def contact_staff(self, interaction: discord.Interaction[Any], message: str) -> None:

        if await self.get_ticket_channel(interaction.user) is not None:
            await interaction.response.send_message(
                "You already have a ticket open with staff. Please message me in DMs to contact staff!", ephemeral=True)
            return None

        await self.create_modmail_ticket(interaction.user, message)

        await interaction.response.send_message("Ticket opened, check your DMs!", ephemeral=True)
        return None

    @staticmethod
    async def send_msg_received(message: str, author: discord.User | discord.Member,
                                send_in: discord.abc.Messageable) -> None:
        msg_embed = discord.Embed(
            title="Message Received",
            description=message,
            colour=discord.Colour.green()
        )
        msg_embed.set_author(name=f"{author.name} ({author.id})", icon_url=author.display_avatar.url)
        await send_in.send(embed=msg_embed)

    @staticmethod
    async def send_msg_sent(message: str, author: discord.User | discord.Member,
                            send_in: discord.abc.Messageable | discord.Interaction[TranspeakBot]) -> None:
        msg_embed = discord.Embed(
            title="Message Sent",
            description=message,
            colour=discord.Colour.orange()
        )
        msg_embed.set_author(name=f"{author.name} ({author.id})", icon_url=author.display_avatar.url)

        if isinstance(send_in, discord.Interaction):
            await send_in.response.send_message(embed=msg_embed)
            return

        await send_in.send(embed=msg_embed)

    async def get_msg_details(self, interaction: discord.Interaction[TranspeakBot], message: str) -> TicketMessageDetails | None:
        server = interaction.guild
        if server is None:
            await interaction.response.send_message("This command can only be used within Transpeak!")
            return None

        channel = interaction.channel
        if not isinstance(channel, TextChannel): return None

        category = channel.category
        if category is None or category != self.ticket_category: return None

        user = await self.get_user(server, channel)
        if user is None:
            await interaction.response.send_message("User not found.")
            return None

        staff_member = interaction.user
        return TicketMessageDetails(server, channel, user, staff_member, message)

    async def get_ticket_channel(self, user: discord.User | discord.Member) -> discord.TextChannel | None:
        await self.load_ticket_channels()
        for channel in self.ticket_channels:

            topic = channel.topic
            if topic is None: continue

            topic_split = topic.split(" ")
            if len(topic_split) < 3: continue

            channel_user_id = topic_split[2]
            if not channel_user_id.isdigit(): continue
            if user.id == int(channel_user_id): return channel
        return None

    @app_commands.command(description="Reply to the user in a Modmail ticket")
    @permission_check(Level.STAFF)
    async def reply(self, interaction: discord.Interaction[TranspeakBot], message: str) -> None:

        ticket_details = await self.get_msg_details(interaction, message)
        if not ticket_details:
            await interaction.response.send_message("Couldn't get ticket details.")
            return None

        try:
            await self.send_msg_received(ticket_details.message, ticket_details.staff_member, ticket_details.user)
        except discord.Forbidden:
            await interaction.response.send_message("User cannot be messaged.")
            return None
        except discord.NotFound:
            await interaction.response.send_message("User not found.")
            return None
        except Exception as e:
            await interaction.response.send_message(f"Error sending message: {e}")

        await self.send_msg_sent(ticket_details.message, ticket_details.staff_member, interaction)

        return None

    @staticmethod
    async def msg_to_string(message: discord.Message) -> str | None:

        embed: discord.Embed | None = None
        if len(message.embeds) != 0:
            embed = message.embeds[0]

        reply = ""
        if message.reference is not None and isinstance(message.reference.resolved, discord.Message):
            reply_message = message.reference.resolved
            reply_message_user = reply_message.author.name
            shortened_reply_message = textwrap.shorten(reply_message.content, 10, placeholder="...")
            reply = f" (In reply to @{reply_message_user}: \"{shortened_reply_message}\")"

        message_content = message.content if not embed else f"{embed.title} - {embed.description}"
        message_author = f"{message.author.name} ({message.author.id})" if not embed else f"{message.author.name} ({message.author.id}), on behalf of {embed.author.name}"

        return f"{message_author}{reply}: {message_content}"

    @app_commands.command(description="Close the ticket you are in")
    @permission_check(Level.STAFF)
    async def close(self, interaction: discord.Interaction[TranspeakBot], reason: str) -> None:

        ticket_details = await self.get_msg_details(interaction, reason)
        if not ticket_details:
            await interaction.response.send_message("Couldn't get ticket details.")
            return None

        await interaction.response.send_message("Closing ticket...")

        ticket_messages = ticket_details.channel.history(oldest_first=True)
        ticket_str = ""
        async for ticket_message in ticket_messages:
            message_str = await self.msg_to_string(ticket_message)
            if message_str is not None: ticket_str += f"{message_str}\n"

        ticket_bytes = ticket_str.encode("utf-8")
        ticket_file = discord.File(io.BytesIO(ticket_bytes), filename="ticket_log.txt")

        ticket_embed = discord.Embed(
            title="Ticket Closed",
            timestamp=datetime.now(),
            description=f"**Reason:** {reason}"
        )
        ticket_embed.set_author(name=interaction.user.name, icon_url=interaction.user.display_avatar.url)
        ticket_embed.set_footer(text=f"{ticket_details.user.name} | {ticket_details.user.id}", icon_url=ticket_details.user.display_avatar.url)

        await self.ticket_log_channel.send(file=ticket_file, embed=ticket_embed)

        try:
            await ticket_details.user.send(embed=ticket_embed)
        except Exception as e:
            print(f"User could not be found when running /close. The user might have left. Error: {e}")

        await ticket_details.channel.delete(reason=f"Ticket closed by {interaction.user.name}")

        return None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author == self.bot.user: return

        channel = message.channel
        if not isinstance(channel, DMChannel): return

        user = message.author

        ticket_channel = await self.get_ticket_channel(user)
        if ticket_channel is None:
            await self.create_modmail_ticket(user, message.content)
            return

        await self.send_msg_received(message.content, message.author, ticket_channel)
        await self.send_msg_sent(message.content, message.author, user)

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(ContactStaff(bot))
    return None