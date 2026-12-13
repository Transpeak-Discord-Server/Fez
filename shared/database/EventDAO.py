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
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, insert, delete
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database import tables
from shared.database import data


class EventDAO:

    def __init__(self, session: AsyncSession):
        self.session = session

    data_to_db_enum = {
        data.EventType.Reminder: tables.EventType.reminder,
        data.EventType.StaffReminder: tables.EventType.staff_reminder,
        data.EventType.TempBanExpiry: tables.EventType.temp_ban_expiry
    }

    db_to_data_enum = {
        tables.EventType.reminder: data.EventType.Reminder,
        tables.EventType.staff_reminder: data.EventType.StaffReminder,
        tables.EventType.temp_ban_expiry: data.EventType.TempBanExpiry
    }

    def db_to_data_event(self, event: tables.Event) -> data.Event:
        return data.Event(event.event_id, event.fire_time, self.db_to_data_enum[event.type], event.data)

    async def get_past_events(self, event_type: data.EventType) -> list[data.Event]:
        event_select = select(tables.Event).where(tables.Event.fire_time <= datetime.now(tz=timezone.utc)).where(tables.Event.type == self.data_to_db_enum[event_type])
        events = (await self.session.execute(event_select)).scalars()
        return_events: list[data.Event] = []
        for event in events:
            return_events.append(self.db_to_data_event(event))
        return return_events

    # returns the first in the list
    async def get_past_event(self, event_type: data.EventType) -> data.Event | None:
        event_select = select(tables.Event).where(tables.Event.fire_time <= datetime.now(tz=timezone.utc)).where(tables.Event.type == self.data_to_db_enum[event_type])
        event = (await self.session.execute(event_select)).scalar_one_or_none()
        if event is None: return None
        return self.db_to_data_event(event)

    async def get_and_delete_past_event(self, event_type: data.EventType) -> data.Event | None:
        event = await self.get_past_event(event_type)
        if event is None: return None
        await self.delete_event(event.id)
        return event

    async def delete_event(self, event_id: int) -> data.Event | None:
        event_delete = delete(tables.Event).returning(tables.Event).where(tables.Event.event_id == event_id)
        event = (await self.session.execute(event_delete)).scalar_one_or_none()
        if event is None: return None
        return self.db_to_data_event(event)

    async def add_event(self, fire_time: datetime, event_type: data.EventType, event_data: dict[Any, Any]) -> data.Event:
        event_insert = insert(tables.Event).returning(tables.Event).values(fire_time=fire_time, type=event_type.value, data=event_data)
        event = (await self.session.execute(event_insert)).scalar_one()
        return self.db_to_data_event(event)

    async def get_events_where(self, *, event_type: data.EventType | None = None, event_data: dict[Any, Any] | None = None) -> list[data.Event]:
        event_select = select(tables.Event)
        if event_type is not None:
            event_select = event_select.where(tables.Event.type == self.data_to_db_enum[event_type])
        if event_data is not None:
            event_select = event_select.where(tables.Event.data == event_data)
        events = (await self.session.execute(event_select)).scalars()
        return_events: list[data.Event] = []
        for event in events:
            return_events.append(self.db_to_data_event(event))
        return return_events

    async def get_events_with_dict_vals(self, event_data: dict[Any, Any], *, event_type: data.EventType | None = None) -> list[data.Event]:
        event_select = select(tables.Event)
        if event_type is not None:
            event_select = event_select.where(tables.Event.type == self.data_to_db_enum[event_type])
        events = (await self.session.execute(event_select)).scalars()
        return_events: list[data.Event] = []
        for event in events:
            add = True
            for key in event_data.keys():
                if event.data[key] != event_data[key]:
                    add = False
                    break
            if add: return_events.append(self.db_to_data_event(event))
        return return_events
