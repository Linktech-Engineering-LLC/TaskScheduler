# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-31
 Modified: 2027-01-02
 File: TaskScheduler/models/stage.py
 Version: 1.0.0
 Description: Maintains pending cron and systemd schedule states.
            Staging is a passive data model. It does not validate,
            convert, install, reload, or otherwise modify schedules
            in the underlying scheduling systems.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import IntFlag, auto
from typing import TYPE_CHECKING, Generic, TypeVar
from uuid import uuid4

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

    match change:
        case StageFlags.CREATED:
            if original is not None or proposed is None:
                raise ValueError(
                    "Created schedules require a proposed state "
                    "and no original state"
                )

        case StageFlags.MODIFIED:
            if original is None or proposed is None:
                raise ValueError(
                    "Modified schedules require both states"
                )

        case StageFlags.DELETED:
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
    def stage_task_change(
        self,
        *,
        original: CronEntry | None,
        proposed: CronEntry | None,
        session_id: str | None = None,
        valid: bool = True,
    ) -> str:
        """
        Stage a Cron schedule change.

        Generate a session ID for new schedules.
        Preserve the original installed state.
        Remove changes that return to their original state.

        No installed crontab is modified.
        """

        # Generate an identity only for a new schedule.
        if session_id is None:
            if original is not None:
                raise ValueError(
                    "Existing schedules require a session_id"
                )

            if proposed is None:
                raise ValueError(
                    "New schedules require a proposed state"
                )

            session_id = uuid4().hex

        # Locate an existing staged change.
        staged_index = next(
            (
                index
                for index, staged in enumerate(self.tasks)
                if staged.session_id == session_id
            ),
            None,
        )

        # Preserve the original installed state.
        if staged_index is not None:
            original = self.tasks[staged_index].original

        # A reverted change requires no staging.
        if original == proposed:
            if staged_index is not None:
                del self.tasks[staged_index]

            return session_id

        # Determine the change type.
        if original is None:
            if proposed is None:
                return session_id

            change = StageFlags.CREATED

        elif proposed is None:
            change = StageFlags.DELETED

        else:
            change = StageFlags.MODIFIED

        validity = (
            StageFlags.VALID
            if valid
            else StageFlags.INVALID
        )

        # Construct the new staged state.
        staged = StagedSchedule(
            session_id=session_id,
            original=(
                replace(original)
                if original is not None
                else None
            ),
            proposed=(
                replace(proposed)
                if proposed is not None
                else None
            ),
            flags=change | validity,
        )

        # Insert or replace the staged entry.
        if staged_index is None:
            self.tasks.append(staged)
        else:
            self.tasks[staged_index] = staged

        return session_id
    def stage_environment_change(
        self,
        *,
        original: EnvironmentVariable | None,
        proposed: EnvironmentVariable | None,
        session_id: str | None = None,
        valid: bool = True,
    ) -> str:
        """
        Stage a Cron environment variable change.

        Generate a session ID for new variables.
        Preserve the original installed state.
        Remove changes that return to their original state.

        No installed crontab is modified.
        """

        # Generate an identity only for a new variable.
        if session_id is None:
            if original is not None:
                raise ValueError(
                    "Existing variables require a session_id"
                )

            if proposed is None:
                raise ValueError(
                    "New variables require a proposed state"
                )

            session_id = uuid4().hex

        # Find an existing staged change.
        staged_index = next(
            (
                index
                for index, staged in enumerate(self.environment)
                if staged.session_id == session_id
            ),
            None,
        )

        # Preserve the original installed state.
        if staged_index is not None:
            original = self.environment[staged_index].original

        # Remove changes that have been reverted.
        if original == proposed:
            if staged_index is not None:
                del self.environment[staged_index]

            return session_id

        # Determine the change type.
        if original is None:
            if proposed is None:
                return session_id

            change = StageFlags.CREATED

        elif proposed is None:
            change = StageFlags.DELETED

        else:
            change = StageFlags.MODIFIED

        validity = (
            StageFlags.VALID
            if valid
            else StageFlags.INVALID
        )

        # Construct the staged entry.
        staged = StagedSchedule(
            session_id=session_id,
            original=(
                replace(original)
                if original is not None
                else None
            ),
            proposed=(
                replace(proposed)
                if proposed is not None
                else None
            ),
            flags=change | validity,
        )

        # Insert or replace the staged entry.
        if staged_index is None:
            self.environment.append(staged)
        else:
            self.environment[staged_index] = staged

        return session_id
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
        