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

from typing import Any, Callable

import discord
from discord import Member, app_commands
import os

from shared.utils.errors import UserPermissionsError
from shared.utils.misc import get_ids, get_member_if_exists
from shared.transpeak_bot import TranspeakBot

CURRENT_PATH = os.path.dirname(__file__)
from enum import Enum

bot_config = TranspeakBot.config
rl_id = bot_config['rl_id']

class Level(Enum):
    REGISTERED = 0
    REGULAR = 1
    HELPER = 2
    STAFF = 3
    LEAD = 4
    ADMIN = 5
    CO_OWNER = 6
    OWNER = 7

class PermissionManager:

    _OWNER = [rl_id['owner']]
    _CO_OWNER = [rl_id['co-owner'], *_OWNER]
    _ADMIN = [rl_id['*'], *_CO_OWNER]
    _LEAD = [rl_id['+'], *_ADMIN]
    _STAFF = [rl_id['staff'], rl_id['staff-junior'], rl_id['on-leave'], rl_id['in-training'], rl_id['-'], *_LEAD]
    _HELPER = [rl_id['helper'], *_STAFF]
    _REGULAR = [rl_id['regular'], *_HELPER]
    _REGISTERED = [rl_id['new'], *_REGULAR]

    _MAPPING = {
        Level.REGISTERED: _REGISTERED,
        Level.REGULAR: _REGULAR,
        Level.HELPER: _HELPER,
        Level.STAFF: _STAFF,
        Level.LEAD: _LEAD,
        Level.ADMIN: _ADMIN,
        Level.CO_OWNER: _CO_OWNER,
        Level.OWNER: _OWNER,
    }

    @classmethod
    def get_roles(cls, level: Level) -> list[int]:
        return cls._MAPPING.get(level, [])


def has_permission(member: Member, permission_level: Level) -> bool:
    user_roles = set(get_ids(member.roles))
    staff_roles = set(PermissionManager.get_roles(permission_level))
    return not user_roles.isdisjoint(staff_roles)

def permission_check(permission_level: Level) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    async def predicate(interaction: discord.Interaction[Any]) -> bool:
        member = interaction.user
        if isinstance(member, discord.User) and interaction.guild is None:
            member = await get_member_if_exists(interaction.client.get_guild(bot_config['server_id']), member.id)
        if isinstance(member, discord.Member) and has_permission(member, permission_level):
            return True
        raise UserPermissionsError(permission_level)

    return app_commands.check(predicate)
