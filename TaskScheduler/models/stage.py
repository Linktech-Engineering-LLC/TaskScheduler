# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-31
 Modified: 2026-12-31
 File: TaskScheduler/models/stage.py
 Version: 1.0.0
 Description: Maintains pending cron and systemd schedule states.
            Staging is a passive data model. It does not validate,
            convert, install, reload, or otherwise modify schedules
            in the underlying scheduling systems.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntFlag, auto
from typing import TYPE_CHECKING, Generic, TypeVar

CronT = TypeVar("CronT")
SystemdT = TypeVar("SystemdT")

if TYPE_CHECKING:
    from ..cron import CronEntry
    from ..environment import EnvironmentVariable
    from ..systemd import SystemdTask

class StageFlags(IntFlag):
    """Describe the pending state and validity of a schedule."""

    NONE = 0

    CREATED = auto()
    MODIFIED = auto()
    DELETED = auto()

    VALID = auto()
    INVALID = auto()


_CHANGE_FLAGS = (
    StageFlags.CREATED
    | StageFlags.MODIFIED
    | StageFlags.DELETED
)

_VALIDITY_FLAGS = StageFlags.VALID | StageFlags.INVALID

_ALL_FLAGS = _CHANGE_FLAGS | _VALIDITY_FLAGS


def _validate_entry(
    original: object | None,
    proposed: object | None,
    flags: StageFlags,
) -> None:
    """Enforce the structural invariants of a staged entry."""

    if int(flags) & ~int(_ALL_FLAGS):
        raise ValueError("Unknown staging flags")

    change = flags & _CHANGE_FLAGS
    validity = flags & _VALIDITY_FLAGS

    if change not in (
        StageFlags.CREATED,
        StageFlags.MODIFIED,
        StageFlags.DELETED,
    ):
        raise ValueError(
            "Exactly one pending change flag is required"
        )

    if validity not in (
        StageFlags.VALID,
        StageFlags.INVALID,
    ):
        raise ValueError(
            "Exactly one validity flag is required"
        )

    if change == StageFlags.CREATED:
        if original is not None or proposed is None:
            raise ValueError(
                "Created schedules require a proposed state "
                "and no original state"
            )

    elif change == StageFlags.MODIFIED:
        if original is None or proposed is None:
            raise ValueError(
                "Modified schedules require both states"
            )

    elif change == StageFlags.DELETED:
        if original is None or proposed is not None:
            raise ValueError(
                "Deleted schedules require an original state "
                "and no proposed state"
            )

@dataclass
class CronStaging:
    """
    Maintain pending changes to a crontab.

    Cron tasks and environment variables are staged
    independently but installed together as one crontab.

    This class stores state only. It does not perform
    validation, serialization, or installation.
    """

    tasks: list[StagedSchedule[CronEntry]] = field(
        default_factory=list
    )

    environment: list[StagedSchedule[EnvironmentVariable]] = field(
        default_factory=list
    )

    @property
    def dirty(self) -> bool:
        """Return whether cron has pending changes."""

        return bool(self.tasks or self.environment)

    @property
    def valid(self) -> bool:
        return (
            all(entry.valid for entry in self.tasks)
            and all(entry.valid for entry in self.environment)
        )
    
    @property
    def can_save(self) -> bool:
        """Return whether cron changes are ready to commit."""

        return self.dirty and self.valid

    def clear(self) -> None:
        """Discard all pending cron changes."""

        self.tasks.clear()
        self.environment.clear()
@dataclass
class SystemdStaging:
    """
    Maintain pending systemd schedule states.

    Each staged entry contains a complete SystemdTask,
    including its timer, service, and schedule descriptor.
    """

    tasks: list[StagedSchedule[SystemdTask]] = field(
        default_factory=list
    )

    @property
    def dirty(self) -> bool:
        return bool(self.tasks)

    @property
    def valid(self) -> bool:
        return all(entry.valid for entry in self.tasks)

    @property
    def can_save(self) -> bool:
        return self.dirty and self.valid

    def clear(self) -> None:
        self.tasks.clear()
        
@dataclass(frozen=True)
class StagedSchedule(Generic[CronT]):
    """Hold the original and proposed state of one schedule."""
    session_id: str
    original: CronT | None
    proposed: CronT | None
    flags: StageFlags

    def __post_init__(self) -> None:
        _validate_entry(
            self.original,
            self.proposed,
            self.flags,
        )

    @property
    def valid(self) -> bool:
        return bool(self.flags & StageFlags.VALID)

    @property
    def change(self) -> StageFlags:
        return self.flags & _CHANGE_FLAGS


@dataclass
class Staging:
    cron: CronStaging = field(
        default_factory=CronStaging
    )

    systemd: SystemdStaging = field(
        default_factory=SystemdStaging
    )

    @property
    def dirty(self) -> bool:
        return self.cron.dirty or self.systemd.dirty

    @property
    def valid(self) -> bool:
        return self.cron.valid and self.systemd.valid

    @property
    def can_save(self) -> bool:
        return self.dirty and self.valid

    def clear(self) -> None:
        self.cron.clear()
        self.systemd.clear()
        