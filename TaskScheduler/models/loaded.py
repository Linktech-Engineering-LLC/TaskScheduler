# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-31
 Modified: 2026-12-31
 File: TaskScheduler/models/loaded.py
 Version: 1.0.0
 Description: Description of this module
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar
from uuid import uuid4

ScheduleT = TypeVar("ScheduleT")


@dataclass
class LoadedSchedule(Generic[ScheduleT]):
    session_id: str
    schedule: ScheduleT


@dataclass
class LoadedCollection(Generic[ScheduleT]):
    entries: list[LoadedSchedule[ScheduleT]] = field(
        default_factory=list
    )

    def load(self, schedules: list[ScheduleT]) -> None:
        """Replace the collection with newly loaded schedules."""

        self.entries = [
            LoadedSchedule(
                session_id=uuid4().hex,
                schedule=schedule,
            )
            for schedule in schedules
        ]

    def get(
        self,
        session_id: str,
    ) -> LoadedSchedule[ScheduleT] | None:
        """Find a loaded schedule by session identity."""

        return next(
            (
                entry
                for entry in self.entries
                if entry.session_id == session_id
            ),
            None,
        )

    def at(
        self,
        index: int,
    ) -> LoadedSchedule[ScheduleT]:
        """Return the schedule at a displayed position."""

        return self.entries[index]

    def clear(self) -> None:
        """Discard the loaded collection."""

        self.entries.clear()