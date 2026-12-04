from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database import tables


class StarboardDAO:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def starboard_message(self, message_id: int, *, staff_board: bool = False) -> int | None:
        star_select = select(tables.Stars).where(tables.Stars.message_id == message_id and tables.Stars.staff_board == staff_board)
        stars = (await self.session.execute(star_select)).scalar()
        if not stars: return None
        return stars.board_message_id

    async def add_to_starboard(self, message_id: int, staff_board: bool, count: int, board_message_id: int, author_id: int) -> None:
        star_insert = insert(tables.Stars).values(message_id=message_id, staff_board=staff_board, count=count, board_message_id=board_message_id, author_id=author_id)
        await self.session.execute(star_insert)
