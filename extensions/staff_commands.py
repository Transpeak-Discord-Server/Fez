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
import os
import pytz
from discord import app_commands
from datetime import datetime
from random import randint, choice, sample
from pathlib import Path

from shared.transpeak_bot import TranspeakBot

PROJECT_PATH = Path(os.path.dirname(__file__)).parent

@app_commands.guild_only()
class StaffCommands(app_commands.Group):

    def __init__(self, bot: TranspeakBot) -> None:
        super().__init__(name="staff")
        self.bot = bot

        self.ZOEY_DATA = self.bot.config['ZOEY_DATA']

    # Aven
    AVEN_USER_ID = 275263004961144833
    AVEN_SLEEP_WINDOW = (2, 8)

    async def aven_time(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        time_uk = datetime.now(pytz.timezone('Europe/London'))
        time_uk_str = time_uk.strftime('%H:%M:%S')
        start, end = self.AVEN_SLEEP_WINDOW
        if end >= time_uk.hour >= start:
            await interaction.response.send_message(f"The time for Aven is {time_uk_str}. She's probably asleep!")
            return None
        await interaction.response.send_message(f"The time for Aven is {time_uk_str}")
        return None

    @app_commands.command()
    async def aven(self, interaction: discord.Interaction[TranspeakBot], time: bool | None) -> None:
        if time:
            await self.aven_time(interaction)
            return None
        await interaction.response.send_message(f"<@{self.AVEN_USER_ID}>, boop!")
        return None


    # Ash
    ASH_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/ash_staff_command.gif')

    @app_commands.command()
    async def ash(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.ASH_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, self.ASH_IMAGE_PATH))
        return None

    # Zoey
    @app_commands.command()
    async def zoey(self, interaction: discord.Interaction[TranspeakBot], member_str: str | None = None) -> None:
        member_int = int(member_str) if member_str and member_str.isdigit() else None

        server = interaction.guild
        if not server: return None

        member = server.get_member(member_int) if member_int else None
        chosen_obj_1, chosen_obj_2 = sample(self.ZOEY_DATA['ZOEY_OBJECTS'], 2)

        await interaction.response.send_message(f"Hello{" " + member.display_name if member else ""}, this is Fez from Transpeak's "
           f"{choice(self.ZOEY_DATA['ZOEY_JOB_TITLES'])}. I'm here to inform you that we have decided to banish "
           f"you to {choice(self.ZOEY_DATA['ZOEY_LOCATIONS'])}. {choice(self.ZOEY_DATA['ZOEY_REACTION'])} you have a chance at "
           f"redemption by finding {choice(self.ZOEY_DATA['ZOEY_STRUCTURES'])} and collecting "
           f"{randint(0,1000)} {chosen_obj_1} and {randint(0,1000)} {chosen_obj_2}. If "
           f"you fail to do so within {randint(1,7)} days we will have no choice but to report "
           f"you for {choice(self.ZOEY_DATA['ZOEY_CRIME'])}. Thank you for your time.")
        return None

    # Cat
    CAT_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/night.gif')

    @app_commands.command()
    async def cat(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.CAT_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'night_staff_command.gif'))
        return None

    # Luna
    LUNA_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/luna_staff_command.png')

    @app_commands.command()
    async def luna(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.LUNA_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'luna_staff_command.png'))
        return None

    # Simon
    SIMON_USER_ID = 1383285080700747837

    @app_commands.command()
    async def simon(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        await interaction.response.send_message(f"<@{self.SIMON_USER_ID}> awoo!")
        return None

    # Ren
    @app_commands.command()
    async def ren(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        await interaction.response.send_message("yo")
        return None

    # Crymson
    CRYMSON_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/frank-iero-six-seven.gif')

    @app_commands.command()
    async def crymson(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.CRYMSON_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'crymson_staff_command.gif'))
        return None

    # Katelyn
    KATELYN_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/katelyn.gif')

    @app_commands.command()
    async def katelyn(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.KATELYN_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'katelyn_staff_command.gif'))
        return None

    # Icarus
    ICARUS_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/icarus.gif')

    @app_commands.command()
    async def icarus(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.ICARUS_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'icarus_staff_command.gif'))
        return None

    # Primrose
    PRIMROSE_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/primrose.gif')

    @app_commands.command()
    async def primrose(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.PRIMROSE_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'primrose_staff_command.gif'))
        return None

    # Primrose #2
    PRIMROSE2_IMAGE_PATH = os.path.join(PROJECT_PATH, 'private/images/primrose_t3.webp')

    @app_commands.command()
    async def primrose_2(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        with open(self.PRIMROSE2_IMAGE_PATH, 'rb') as f:
            await interaction.response.send_message(file=discord.File(f, 'primrose_t3_command.gif'))
        return None

async def setup(bot: TranspeakBot) -> None:
    bot.tree.add_command(StaffCommands(bot))
