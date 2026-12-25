# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-25
 Modified: 2026-12-25
 File: tests/systemd/test_timer_builder.py
 Version: 1.0.0
 Description: Description of this module
"""
from pathlib import Path

from TaskScheduler.systemd.builder import build_timer_unit
from TaskScheduler.systemd.models import (
    ParsedUnitFile,
    ParsedUnitSection,
)


def test_build_timer_unit_extended_options() -> None:
    """Verify timer options and unknown directives survive parsing."""

    unit_section = ParsedUnitSection(
        name="Unit",
        entries={"Description": ["Extended timer test"]},
        comments_before=[],
        comments_inline={},
    )

    timer_section = ParsedUnitSection(
        name="Timer",
        entries={
            "OnCalendar": ["daily", "Mon..Fri 08:00"],
            "OnBootSec": ["5min"],
            "OnUnitActiveSec": ["1h"],
            "AccuracySec": ["30s"],
            "RandomizedDelaySec": ["10min"],
            "RandomizedOffsetSec": ["5min"],
            "Persistent": ["yes"],
            "FixedRandomDelay": ["yes"],
            "OnClockChange": ["yes"],
            "OnTimezoneChange": ["no"],
            "WakeSystem": ["yes"],
            "RemainAfterElapse": ["no"],
            "Unit": ["backup.service"],
            "CustomTimerOption": ["custom-value"],
        },
        comments_before=[],
        comments_inline={},
    )

    parsed = ParsedUnitFile(
        path=Path("/tmp/backup.timer"),
        sections={"Unit": unit_section, "Timer": timer_section},
        file_comments=[],
    )

    timer = build_timer_unit(
        name="backup.timer",
        parsed=parsed,
        merged_timer=timer_section,
    )

    assert timer.description == "Extended timer test"
    assert timer.on_calendar == ["daily", "Mon..Fri 08:00"]

    assert timer.monotonic == {
        "OnBootSec": "5min",
        "OnUnitActiveSec": "1h",
    }

    assert timer.accuracy_sec == "30s"
    assert timer.randomized_delay_sec == "10min"
    assert timer.randomized_offset_sec == "5min"

    assert timer.persistent is True
    assert timer.fixed_random_delay is True
    assert timer.on_clock_change is True
    assert timer.on_timezone_change is False
    assert timer.wake_system is True
    assert timer.remain_after_elapse is False

    assert timer.unit == "backup.service"

    assert timer.unsupported_directives == {
        "Timer.CustomTimerOption": ["custom-value"]
    }
