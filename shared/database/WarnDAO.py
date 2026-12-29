from datetime import datetime

from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database import tables, data
from shared.database.UserDAO import UserDAO


class WarnDAO:

    data_to_db_enum = {
        data.WarnType.Hard: tables.WarnType.hard,
        data.WarnType.Soft: tables.WarnType.soft,
        data.WarnType.Staff: tables.WarnType.staff
    }

    db_to_data_enum = {
        tables.WarnType.hard: data.WarnType.Hard,
        tables.WarnType.soft: data.WarnType.Soft,
        tables.WarnType.staff: data.WarnType.Staff,
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    def db_to_data_warn(self, warn: tables.Warn) -> data.Warn:
        return data.Warn(warn.warn_id, warn.user_id, warn.reason, warn.issuer_id, warn.warn_timestamp, self.db_to_data_enum[warn.warn_type])

    async def get_warns(self, user_id: int) -> list[data.Warn]:
        warn_select = select(tables.Warn).where(tables.Warn.user_id == user_id)
        warns = (await self.session.execute(warn_select)).scalars()
        return [self.db_to_data_warn(x) for x in warns]

    async def add_warn(self, user_id: int, reason: str, issuer_id: int, timestamp: datetime, warn_type: data.WarnType) -> data.Warn:
        await UserDAO(self.session).ensure_user(user_id)
        await UserDAO(self.session).ensure_user(issuer_id)
        warn_insert = insert(tables.Warn).returning(tables.Warn).values(user_id=user_id, reason=reason, issuer_id=issuer_id, warn_timestamp=timestamp, warn_type=warn_type.value)
        warn = (await self.session.execute(warn_insert)).scalar()
        if not warn: raise RuntimeError("Could not insert warn.")
        return self.db_to_data_warn(warn)

    async def edit_warn(self, warn_id: int, *, reason: str | None = None, warn_type: data.WarnType | None = None) -> data.Warn:
        warn_update = update(tables.Warn).returning(tables.Warn).where(tables.Warn.warn_id == warn_id)
        if reason is not None:
            warn_update = warn_update.values(reason=reason)
        if warn_type is not None:
            warn_update = warn_update.values(warn_type=warn_type.value)
        warn = (await self.session.execute(warn_update)).scalar_one()
        return self.db_to_data_warn(warn)

    async def remove_warn(self, warn_id: int) -> None:
        warn_delete = delete(tables.Warn).returning(tables.Warn).where(tables.Warn.warn_id == warn_id)
        (await self.session.execute(warn_delete)).scalar_one()