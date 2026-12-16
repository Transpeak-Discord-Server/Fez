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
import math
import re
from functools import singledispatch
import datetime
from typing import Iterable, Protocol, Any

import discord
from discord import Member, User

from shared.utils.errors import NotInServerError

def __init__():
    pass

class HasId(Protocol):
    id: int

def get_ids(items: Iterable[HasId]) -> list[int]:
    return [item.id for item in items]

def get_week() -> int:
    a = datetime.datetime(2017, 7, 31, 00, 00, 00)
    b = datetime.datetime.now()
    return int((b - a).total_seconds() / (7 * 24 * 60 * 60))

# Get member / user

async def get_member_or_user(server: discord.Guild, bot: discord.Client, user_id: int) -> Member | User | None:
    try:
        return server.get_member(user_id) or await server.fetch_member(user_id)
    except discord.NotFound: pass
    try:
        return bot.get_user(user_id) or await bot.fetch_user(user_id)
    except discord.NotFound:
        return None

async def get_member_if_exists(server: discord.Guild, user_id: int) -> Member | None:
    try:
        return server.get_member(user_id) or await server.fetch_member(user_id)
    except discord.NotFound: return None

# format time

@singledispatch
def format_time(time: Any, time_format: str = "t") -> str:
    return f"<t:{int(time)}:{time_format}>"

@format_time.register(datetime.datetime)
def _(time: datetime.datetime, time_format: str = "t") -> str:
    return format_time(int(time.timestamp()), time_format)

async def require_server(interaction: discord.Interaction[Any]) -> discord.Guild:
    guild = interaction.guild
    if guild is None:
        raise NotInServerError()
    return guild

# other

async def send_split_message_embeds(where: discord.abc.Messageable, message: str, embeds: list[discord.Embed], *, max_msg_len: int = 2000, max_embeds: int = 10, message_delims: tuple[str, ...] = ('\n', ' ')) -> list[discord.Message]:
    num_embed_messages = math.ceil(len(embeds) / max_embeds)

    messages: list[discord.Message] = []

    for embed_message in range(num_embed_messages):
        begin = embed_message * max_embeds
        end = begin + max_embeds

        if end > len(embeds):
            embed_msg_x = embeds[begin:]
        else:
            embed_msg_x = embeds[begin:end]

        if embed_message == 0:
            messages.append(*(await send_split_message(where, message, max_msg_len=max_msg_len, max_embeds=max_embeds, message_delims=message_delims, embeds=embed_msg_x)))
        else:
            messages.append(await where.send(embeds=embed_msg_x))

    return messages


async def send_split_message(where: discord.abc.Messageable, message: str, *, max_msg_len: int = 2000, max_embeds: int = 10, message_delims: tuple[str, ...] = ('\n', ' '), embeds: list[discord.Embed] | None = None) -> list[discord.Message]:

    if embeds and len(embeds) > max_embeds:
        raise ValueError(f"Cannot send more than {max_embeds} embeds in one message")

    msg_pos = 0
    end = len(message)

    messages: list[discord.Message] = []

    while msg_pos < end:

        limit = -1
        max_char = msg_pos + (max_msg_len-1)

        if end <= max_char:
            if embeds:
                messages.append(await where.send(message[msg_pos:], embeds=embeds))
            else:
                messages.append(await where.send(message[msg_pos:]))
            return messages

        for delim in message_delims:
            if limit == -1:
                limit = message.rfind(delim, msg_pos, max_char)

        if limit == -1:
            limit = min(len(message), max_char)

        if limit == msg_pos:
            msg_pos += 1
            continue

        messages.append(await where.send(message[msg_pos:limit]))


        msg_pos = limit + 1 if message[limit] in message_delims else limit

    return messages

duration_regex = r"^(?:(\d+)y)?(?:(\d+)mo)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$"

def duration_to_datetime(duration: str) -> datetime.datetime | None:
    match = re.match(duration_regex, duration)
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