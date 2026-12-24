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
from typing import Any

import discord
import os
from pathlib import Path
from dotenv import load_dotenv

from typing import override

from shared.transpeak_bot import TranspeakBot
from shared.database.UserDAO import UserDAO

class Fez(TranspeakBot):
    def __init__(self, bot_extensions: list[str], intents: discord.Intents, **kwargs: Any):
        super().__init__(bot_extensions, intents, **kwargs)
        print(intents.members)

    async def catch_up_membership(self) -> None:
        actives: set[int] = set()
        for guild in self.guilds:
            for member in guild.members:
                actives.add(member.id)

        db_actives: set[int]
        db_inactives: set[int]
        async with self.database.get_session() as session:
            user_dao = UserDAO(session)
            db_actives = await user_dao.get_all_ids_by_active(True)
            db_inactives = await user_dao.get_all_ids_by_active(False)
            await user_dao.bulk_set_active(db_actives - actives, False)
            await user_dao.bulk_set_active(actives.union(db_inactives), True)



    @override
    async def on_ready(self) -> None:
        await super().on_ready()
        await self.catch_up_membership()

    async def on_member_join(self, member: discord.Member) -> None:
        print(f"{member.name} joined {member.guild.name}")
        async with self.database.get_session() as session:
            user_dao = UserDAO(session)
            _ = await user_dao.update_user(member.id, active=True)

    async def on_member_remove(self, member: discord.Member) -> None:
        async with self.database.get_session() as session:
            user_dao = UserDAO(session)
            _ = await user_dao.update_user(member.id, active=False)


class Main:

    FEZ_DIR = Path(__file__).resolve().parent

    bot_extensions = [
        'extensions.staff_commands',
        'extensions.manage_extensions',
        'extensions.message_logging',
        'extensions.ban',
        'extensions.speak',
        'extensions.user',
        'extensions.message_count',
        'extensions.timeout',
        'extensions.mentionfind',
        'extensions.channel',
        'extensions.roles',
        'extensions.warn',
        'extensions.kick',
        'extensions.venting_void',
        'extensions.optin',
        'extensions.reminders',
        'extensions.temporary_ban',
        'extensions.topics',
        'extensions.info_messages',
        'extensions.actionlog'
    ]

    intents = discord.Intents.all()

    def run(self) -> None:
        load_dotenv(dotenv_path=self.FEZ_DIR / '..' / '.env')

        token = os.getenv("FEZ_TOKEN")
        if not token:
            raise ValueError("Fez token not found in .env file.")

        discord.utils.setup_logging()

        client = Fez(self.bot_extensions, self.intents, help_command=None)
        client.run(token)

if __name__ == "__main__":
    Main().run()
