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
import inspect
import functools
from dataclasses import dataclass
from shared.transpeak_bot import TranspeakBot
from collections.abc import Callable, Awaitable


@dataclass
class LogInfoBuilder:
    title: str | None = None
    color: discord.Colour | None = None
    description: str | None = None
    fields: dict[str, str | None] | None = None
    target: discord.Member | discord.User | None = None
    silent: bool = False

    def override_with(self, other: LogInfoBuilder) -> None:
        self.color = other.color if self.color is None else self.color
        self.title = other.title if self.title is None else self.title
        self.description = (
            other.description if self.description is None else self.description
        )
        if self.fields is None and other.fields is not None:
            self.fields = other.fields
        if self.fields is not None and other.fields is not None:
            self.fields = self.fields | other.fields

        self.target = other.target if self.target is None else self.target
        self.silent = self.silent or other.silent


class LogInfo:
    title: str | None
    color: discord.Colour
    description: str | None
    fields: dict[str, str | None]
    target: discord.User | discord.Member | None
    silent: bool

    def __init__(self, config: LogInfoBuilder) -> None:
        self.title = config.title
        self.color = config.color or discord.Colour.blurple()
        self.description = config.description
        self.fields = config.fields or {}
        self.target = config.target
        self.silent = config.silent

    def create_embed(self) -> discord.Embed:
        embed = discord.Embed(
            title=self.title,
            colour=self.color,
            description=self.description,
            timestamp=discord.utils.utcnow(),
        )
        for name, value in self.fields.items():
            if value is not None:
                embed.add_field(name=name, value=value)

        if self.target is not None:
            embed.set_author(
                name=f"{self.target.display_name} ({self.target.id})",
                icon_url=self.target.display_avatar,
            )

        return embed


def action_log[**P](
    channel_name: str,
    color: discord.Colour | None = None,
    title: str | None = None,
    description: str | None = None,
    field_map: dict[str, str] | None = None,
    target_field: str | None = None,
    interaction_field: str = "interaction",
) -> Callable[
    [Callable[P, Awaitable[LogInfoBuilder | None]]],
    Callable[P, Awaitable[LogInfoBuilder | None]],
]:
    log_info = LogInfoBuilder(
        color=color,
        title=title,
        description=description,
    )

    def decorator(
        func: Callable[P, Awaitable[LogInfoBuilder | None]],
    ) -> Callable[P, Awaitable[LogInfoBuilder | None]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> LogInfoBuilder | None:
            custom_info: LogInfoBuilder | None = await func(*args, **kwargs)

            signature = inspect.signature(func)
            bound_args = signature.bind(*args, **kwargs)
            bound_args.apply_defaults()

            interaction = bound_args.arguments[interaction_field]

            if field_map is not None:
                log_info.fields = {}
                for name, arg in field_map.items():
                    value = bound_args.arguments.get(arg)
                    log_info.fields[name] = value

            log_info.target = (
                None
                if target_field is None
                else bound_args.arguments.get(target_field)
                if target_field is not None
                else None
            )

            if custom_info is not None:
                log_info.override_with(custom_info)

            log_config = LogInfo(log_info)
            if not log_config.silent:
                embed = log_config.create_embed().set_footer(
                    text=f"{interaction.user.display_name} ({interaction.user.id})",
                    icon_url=interaction.user.display_avatar,
                )

                bot: TranspeakBot = interaction.client
                channel_id = bot.config["ch_id"][channel_name]
                channel = bot.get_channel(channel_id)
                assert isinstance(channel, discord.abc.Messageable)
                await channel.send(embed=embed)

            return custom_info

        return wrapper

    return decorator
