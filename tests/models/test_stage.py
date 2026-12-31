# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-31
 Modified: 2026-12-31
 File: tests/models/test_stage.py
 Version: 1.0.0
 Status: Testing
 Description: Unit tests for the unified TaskScheduler staging model.
"""

from pathlib import Path

import pytest

from TaskScheduler.cron import CronEntry
from TaskScheduler.models import (
    StagedSchedule,
    StageFlags,
    Staging,
)
from TaskScheduler.systemd.models import (
    SystemdScheduleDescriptor,
    SystemdServiceUnit,
    SystemdTask,
    SystemdTimerUnit,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def session_id() -> str:
    return "test-session-001"
@pytest.fixture
def systemd_schedule() -> SystemdTask:
    timer = SystemdTimerUnit(
        name="backup.timer",
        fragment_path=Path("/etc/systemd/system/backup.timer"),
        on_calendar=["*-*-* 02:00:00"],
    )

    service = SystemdServiceUnit(
        name="backup.service",
        fragment_path=Path("/etc/systemd/system/backup.service"),
        exec_start=["/usr/local/bin/backup"],
    )

    descriptor = SystemdScheduleDescriptor(
        calendar=["*-*-* 02:00:00"],
        calendar_comments=[],
        monotonic={},
        monotonic_comments=[],
        accuracy_sec=None,
        randomized_delay_sec=None,
        persistent=False,
        unit_state="enabled",
        load_state="loaded",
        fragment_path=timer.fragment_path,
        dropins=[],
        source_path=None,
        generated_by=None,
        comments=[],
        timer_section_comments=[],
        schedule_comments={},
    )

    return SystemdTask(
        timer=timer,
        service=service,
        schedule=descriptor,
    )
    
@pytest.fixture
def original_schedule() -> CronEntry:
    return CronEntry(
        minute="0",
        hour="2",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/backup",
    )


@pytest.fixture
def modified_schedule() -> CronEntry:
    return CronEntry(
        minute="30",
        hour="2",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/backup",
    )

@pytest.fixture
def new_schedule() -> CronEntry:
    return CronEntry(
        minute="0",
        hour="3",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/cleanup",
    )

# ---------------------------------------------------------------------------
# StageFlags
# ---------------------------------------------------------------------------


def test_stage_flags_none() -> None:
    assert StageFlags.NONE == 0


def test_stage_flags_are_distinct() -> None:
    flags = [
        StageFlags.CREATED,
        StageFlags.MODIFIED,
        StageFlags.DELETED,
        StageFlags.VALID,
        StageFlags.INVALID,
    ]

    assert len(set(flags)) == len(flags)


def test_stage_flags_can_be_combined() -> None:
    flags = StageFlags.CREATED | StageFlags.VALID

    assert flags & StageFlags.CREATED
    assert flags & StageFlags.VALID
    assert not flags & StageFlags.DELETED


# ---------------------------------------------------------------------------
# Valid staged schedule states
# ---------------------------------------------------------------------------


def test_stage_created(
    new_schedule: CronEntry,
    session_id: str
) -> None:
    entry = StagedSchedule(
        session_id=session_id,
        original=None,
        proposed=new_schedule,
        flags=StageFlags.CREATED | StageFlags.VALID,
    )

    assert entry.original is None
    assert entry.proposed == new_schedule
    assert entry.change == StageFlags.CREATED
    assert entry.valid


def test_stage_modified(
    original_schedule: CronEntry,
    modified_schedule: CronEntry,
    session_id: str,
) -> None:
    entry = StagedSchedule(
        session_id=session_id,
        original=original_schedule,
        proposed=modified_schedule,
        flags=StageFlags.MODIFIED | StageFlags.VALID,
    )

    assert entry.original == original_schedule
    assert entry.proposed == modified_schedule
    assert entry.change == StageFlags.MODIFIED
    assert entry.valid


def test_stage_deleted(
    original_schedule: CronEntry,
    session_id: str
) -> None:
    entry = StagedSchedule(
        session_id=session_id,
        original=original_schedule,
        proposed=None,
        flags=StageFlags.DELETED | StageFlags.VALID,
    )

    assert entry.original == original_schedule
    assert entry.proposed is None
    assert entry.change == StageFlags.DELETED
    assert entry.valid


def test_stage_invalid_schedule(
    new_schedule: CronEntry,
    session_id: str
) -> None:
    entry = StagedSchedule(
        session_id=session_id,
        original=None,
        proposed=new_schedule,
        flags=StageFlags.CREATED | StageFlags.INVALID,
    )

    assert not entry.valid
    assert entry.change == StageFlags.CREATED


# ---------------------------------------------------------------------------
# Invalid staging states
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "flags",
    [
        StageFlags.NONE,
        StageFlags.VALID,
        StageFlags.CREATED,
        StageFlags.CREATED | StageFlags.MODIFIED | StageFlags.VALID,
        StageFlags.CREATED | StageFlags.DELETED | StageFlags.VALID,
        StageFlags.CREATED | StageFlags.VALID | StageFlags.INVALID,
    ],
)
def test_invalid_flag_combinations(
    flags: StageFlags,
    new_schedule: CronEntry,
    session_id: str
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=flags,
        )


def test_created_requires_proposed(session_id: str) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=None,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )


def test_created_rejects_original(
    original_schedule: CronEntry,
    new_schedule: CronEntry,
    session_id: str,
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=original_schedule,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )


def test_modified_requires_original(
    modified_schedule: str,
    session_id: str,
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=modified_schedule,
            flags=StageFlags.MODIFIED | StageFlags.VALID,
        )


def test_modified_requires_proposed(
    original_schedule: CronEntry,
    session_id: str,
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=original_schedule,
            proposed=None,
            flags=StageFlags.MODIFIED | StageFlags.VALID,
        )


def test_deleted_requires_original(session_id: str) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=None,
            flags=StageFlags.DELETED | StageFlags.VALID,
        )


def test_deleted_rejects_proposed(
    original_schedule: CronEntry,
    modified_schedule: CronEntry,
    session_id: str,
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=original_schedule,
            proposed=modified_schedule,
            flags=StageFlags.DELETED | StageFlags.VALID,
        )


def test_unknown_flags(
    new_schedule: CronEntry,
    session_id: str
) -> None:
    with pytest.raises(ValueError):
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID | StageFlags(64),
        )


# ---------------------------------------------------------------------------
# Staging container
# ---------------------------------------------------------------------------


def test_staging_initial_state() -> None:
    staging: Staging = Staging()

    assert staging.cron.tasks == []
    assert staging.cron.environment == []
    assert staging.systemd.tasks == []
    assert not staging.dirty
    assert staging.valid
    assert not staging.can_save


def test_staging_cron_dirty(
    new_schedule: CronEntry,
    session_id: str,
) -> None:
    staging: Staging = Staging()

    staging.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    assert staging.dirty
    assert staging.valid
    assert staging.can_save


def test_staging_systemd_dirty(
        systemd_schedule: SystemdTask,
        session_id: str,
    ) -> None:
    staging: Staging = Staging()

    staging.systemd.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=systemd_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    assert staging.dirty
    assert staging.valid
    assert staging.can_save


def test_staging_both_systems(
    new_schedule: CronEntry,
    systemd_schedule: SystemdTask,
    session_id: str,
) -> None:
    staging: Staging = Staging()

    staging.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    staging.systemd.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=systemd_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    assert len(staging.cron.tasks) == 1
    assert len(staging.systemd.tasks) == 1
    assert staging.dirty
    assert staging.can_save


def test_staging_invalid_entry_prevents_save(
    new_schedule: CronEntry,
    session_id: str,
) -> None:
    staging: Staging = Staging()

    staging.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.INVALID,
        )
    )

    assert staging.dirty
    assert not staging.valid
    assert not staging.can_save


def test_staging_mixed_validity(
    new_schedule: CronEntry,
    systemd_schedule: SystemdTask,
    session_id: str,
) -> None:
    staging: Staging = Staging()

    staging.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    staging.systemd.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=systemd_schedule,
            flags=StageFlags.CREATED | StageFlags.INVALID,
        )
    )

    assert staging.dirty
    assert not staging.valid
    assert not staging.can_save


def test_staging_clear(
    new_schedule: CronEntry,
    systemd_schedule: SystemdTask,
    session_id: str,
) -> None:
    staging: Staging = Staging()

    staging.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=new_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    staging.systemd.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=systemd_schedule,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    staging.clear()

    assert staging.cron.tasks == []
    assert staging.cron.environment == []
    assert staging.systemd.tasks == []
    assert not staging.dirty
    assert staging.valid
    assert not staging.can_save


def test_staging_collections_are_independent(session_id: str) -> None:
    first: Staging = Staging()
    second: Staging = Staging()

    first.cron.tasks.append(
        StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=CronEntry(
                minute="0",
                hour="2",
                dom="*",
                month="*",
                dow="*",
                command="/usr/local/bin/test",
            ),
            flags=StageFlags.CREATED | StageFlags.VALID,
        )
    )

    assert first.dirty
    assert not second.dirty
    assert second.cron.tasks == []
    assert second.cron.environment == []

