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
from typing import TYPE_CHECKING, Any

import discord
from discord import app_commands
from discord.app_commands import AppCommandError
from discord.ext import commands

if TYPE_CHECKING:
    from shared.utils.permissions import Level

class SendUserError(Exception):
    user_message: str
    ephemeral: bool = False

    def __init__(self, message: str = "Something went wrong! Please contact a member of staff for help.", *args):
        self.user_message = message


class NotInServerError(AppCommandError, SendUserError):

    def __init__(self, message: str = "This command can only be used within Transpeak."):
        self.user_message = message
        self.ephemeral = True
        super().__init__(message)


class ConfigError(SendUserError):

    def __init__(self, message: str = "Invalid bot config"):
        self.user_message = "Something went wrong with the bot! Please report this error to a staff member."
        super().__init__(message)


class UserPermissionsError(app_commands.CheckFailure, SendUserError):

    def __init__(self, required_perms: "Level"):
        self.ephemeral = True
        from shared.utils.permissions import Level

        if required_perms == Level.REGISTERED:
            self.user_message = "You need to be registered to do that! Please ping a staff member for help."
        else:
            self.user_message = f"You need to be a {required_perms} to do that!"
        self.required_perms = required_perms
        super().__init__(f"User tried to use a command for {required_perms.name}")


### Error handlers ###

async def send_user_error(error: SendUserError, interaction: discord.Interaction[Any] | commands.Context[Any]) -> None:
    if isinstance(interaction, discord.Interaction):
        if interaction.response.is_done():
            await interaction.followup.send(error.user_message, ephemeral=error.ephemeral)
            return
        await interaction.response.send_message(error.user_message, ephemeral=error.ephemeral)
        return
    await interaction.reply(error.user_message)

async def tree_error(interaction: discord.Interaction[Any], error: Exception) -> None:
    if isinstance(error, app_commands.CommandInvokeError):
        error = error.original
    if isinstance(error, app_commands.TransformerError):
        new_error = SendUserError()
        new_error.user_message = f"Could not convert '{error.value}' to the required type"
        new_error.ephemeral = True
        error = new_error
    if isinstance(error, SendUserError):
        await send_user_error(error, interaction)
    else:
        user_error = SendUserError()
        await send_user_error(user_error, interaction)
    print(error)

async def command_error(ctx: commands.Context[Any], error: Exception) -> None:
    if isinstance(error, commands.CommandInvokeError):
        error = error.original
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, SendUserError):
        await send_user_error(error, ctx)
    else:
        user_error = SendUserError()
        await send_user_error(user_error, ctx)
    print(error)
