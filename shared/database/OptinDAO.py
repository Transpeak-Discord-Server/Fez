from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database import tables, data

class OptinDAO:
    def __init__(self, session: AsyncSession):
        self.session = session

    def db_to_data_optin_ban(self, optin_ban: tables.OptinBan) -> data.Optinban:
        return data.Optinban(optin_ban.user_id, optin_ban.channel_name)

    async def get_optin_bans(self, user_id: int) -> list[data.Optinban]:
        optin_ban_select = select(tables.OptinBan).where(tables.OptinBan.user_id == user_id)
        optin_bans = (await self.session.execute(optin_ban_select)).scalars()

        return [self.db_to_data_optin_ban(x) for x in optin_bans]

    async def add_optin_ban(self, user_id: int, channel_name: str) -> data.Optinban:
        optin_ban_insert = insert(tables.OptinBan).returning(tables.OptinBan).values(user_id=user_id, channel_name=channel_name)
        optin_ban = (await self.session.execute(optin_ban_insert)).scalar()

        if not optin_ban: raise RuntimeError("Could not insert optin ban.")

        return self.db_to_data_optin_ban(optin_ban)

    async def remove_optin_ban(self, user_id: int, channel_name: str) -> None:
        optin_ban_delete = delete(tables.OptinBan).returning(tables.OptinBan).where(tables.OptinBan.user_id == user_id and tables.OptinBan.channel_name == channel_name)

        (await self.session.execute(optin_ban_delete)).scalar_one()