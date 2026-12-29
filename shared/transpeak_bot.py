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
import json
import os
from pathlib import Path
from typing import Any

import discord
from discord import app_commands, Interaction
from discord.app_commands import AppCommandError
from discord.ext import commands

from shared.database.__main__ import get_database
from shared.utils.errors import tree_error, command_error
from dotenv import load_dotenv

FILE_PATH = Path(os.path.dirname(__file__))
env_file_path = FILE_PATH / ".." / ".env"
load_dotenv(env_file_path)

server_config = os.getenv("SERVER_CONFIG")
if server_config is None:
    raise ValueError("server config not found in .env file")
server_config_str: str = server_config # to make type checkers happy

bot_config = os.getenv("BOT_CONFIG")
if bot_config is None:
    raise ValueError("bot config not found in .env file")
bot_config_str: str = bot_config # to make type checkers happy

class TranspeakBotTree(app_commands.CommandTree):
    async def on_error(self, interaction: Interaction[Any], error: AppCommandError, /) -> None:
        await tree_error(interaction, error)

class TranspeakBot(commands.Bot):
    """Only includes things common to any bot on Transpeak.
    The bot in extensions can be typed as TranspeakBot (instead of commands.Bot) for easy access to the database."""

    database = get_database()
    server_config = json.load(open(os.path.join(FILE_PATH, server_config_str)))
    config = json.load(open(os.path.join(FILE_PATH, bot_config_str)))

    def __init__(self, bot_extensions: list[str], intents: discord.Intents, **kwargs: Any):
        # noinspection PyTypeChecker
        super().__init__(command_prefix="!", tree_cls=TranspeakBotTree, intents=intents, **kwargs)
        self.bot_extensions = bot_extensions

    async def setup_hook(self) -> None:

        for extension in self.bot_extensions:
            try:
                await self.load_extension(extension, package=__package__)
                print(f"Loaded extension: {extension}")
            except commands.ExtensionError as e:
                print(f"Failed to load extension {extension}: {e}")
        print("Syncing...")
        await self.tree.sync()
        print("Successfully synced!")

    async def on_ready(self) -> None:
        print(f'{self.user} has finished booting.')

    async def on_command_error(self, ctx: commands.Context[Any], error: Exception) -> None:
        await command_error(ctx, error)