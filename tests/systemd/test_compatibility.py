# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: tests/systemd/test_compatibility.py
Version: 1.0.0
Description: Tests for systemd-to-cron task compatibility.
"""

from pathlib import Path

import pytest

from TaskScheduler.systemd.compatibility import (
    check_cron_compatibility,
)
from TaskScheduler.systemd.models import (
    SystemdScheduleDescriptor,
    SystemdServiceUnit,
    SystemdTask,
    SystemdTimerUnit,
)


def make_task(
    calendar: list[str] | None = None,
    monotonic: dict[str, str] | None = None,
    persistent: bool = False,
    randomized_delay: str | None = None,
    commands: list[str] | None = None,
    service_type: str | None = "oneshot",
) -> SystemdTask:
    """
    Construct a minimal SystemdTask for compatibility testing.
    """

    timer = SystemdTimerUnit(
        name="test.timer",
        fragment_path=Path("/tmp/test.timer"),
        on_calendar=(
            ["daily"] if calendar is None else calendar
        ),
    )

    service = SystemdServiceUnit(
        name="test.service",
        fragment_path=Path("/tmp/test.service"),
        exec_start=(
            ["/usr/bin/true"] if commands is None else commands
        ),
        type=service_type,
    )

    schedule = SystemdScheduleDescriptor(
        calendar=timer.on_calendar,
        calendar_comments=[],
        monotonic=monotonic or {},
        monotonic_comments=[],
        accuracy_sec=None,
        randomized_delay_sec=randomized_delay,
        persistent=persistent,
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
        schedule=schedule,
    )


@pytest.mark.parametrize(
    "calendar, expected",
    [
        (["daily"], "0 0 * * *"),
        (["weekly"], "0 0 * * 1"),
        (["monthly"], "0 0 1 * *"),
        (["Mon..Fri 08:30"], "30 8 * * 1,2,3,4,5"),
        (["*-12-25 09:00"], "0 9 25 12 *"),
    ],
)
def test_compatible_tasks(calendar, expected):
    task = make_task(calendar=calendar)

    result = check_cron_compatibility(task)

    assert result.compatible is True
    assert result.reason == ""
    assert result.cron_expression == expected


@pytest.mark.parametrize(
    "calendar",
    [
        [],
        ["daily", "weekly"],
        ["*-*-* 12:00:30"],
        ["2026-12-25 09:00"],
        ["Mon *-*-01 08:00"],
    ],
)
def test_incompatible_calendars(calendar):
    task = make_task(calendar=calendar)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert result.reason
    assert result.cron_expression is None


@pytest.mark.parametrize(
    "monotonic",
    [
        {"OnBootSec": "5min"},
        {"OnActiveSec": "10min"},
        {"OnUnitActiveSec": "1h"},
        {"OnUnitInactiveSec": "30min"},
    ],
)
def test_monotonic_timers_rejected(monotonic):
    task = make_task(monotonic=monotonic)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "Monotonic" in result.reason


def test_persistent_timer_rejected():
    task = make_task(persistent=True)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "Persistent" in result.reason


@pytest.mark.parametrize(
    "delay",
    [
        "5min",
        "30s",
        "1h",
    ],
)
def test_randomized_delay_rejected(delay):
    task = make_task(randomized_delay=delay)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "Randomized" in result.reason


@pytest.mark.parametrize(
    "commands",
    [
        [],
        ["/usr/bin/true", "/usr/bin/false"],
    ],
)
def test_invalid_command_count_rejected(commands):
    task = make_task(commands=commands)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "ExecStart" in result.reason


@pytest.mark.parametrize(
    "service_type",
    [
        "simple",
        "forking",
        "notify",
        "dbus",
    ],
)
def test_unsupported_service_types_rejected(service_type):
    task = make_task(service_type=service_type)

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "service type" in result.reason


def test_user_rejected():
    task = make_task()
    task.service.user = "root"

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "User/Group" in result.reason


def test_group_rejected():
    task = make_task()
    task.service.group = "developers"

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "User/Group" in result.reason


def test_working_directory_rejected():
    task = make_task()
    task.service.working_directory = Path("/opt/tasks")

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "WorkingDirectory" in result.reason


def test_environment_rejected():
    task = make_task()
    task.service.environment["PATH"] = "/usr/local/bin"

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "Environment" in result.reason
    
@pytest.mark.parametrize(
    "directive, value",
    [
        ("ExecStartPre", "/usr/bin/prepare"),
        ("ExecStartPost", "/usr/bin/cleanup"),
        ("ExecCondition", "/usr/bin/check"),
        ("ExecStop", "/usr/bin/stop"),
        ("ExecStopPost", "/usr/bin/finalize"),
        ("Restart", "always"),
        ("Requires", "network-online.target"),
        ("Wants", "network-online.target"),
        ("After", "network-online.target"),
        ("Before", "shutdown.target"),
        ("ConditionPathExists", "/etc/example.conf"),
        ("AssertPathExists", "/etc/example.conf"),
        ("RootDirectory", "/srv/chroot"),
        ("RootImage", "/srv/root.img"),
        ("PrivateNetwork", "yes"),
    ],
)
def test_unsupported_service_directives_rejected(
    directive,
    value,
):
    task = make_task()

    task.service.unsupported_directives[directive] = [value]

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert directive in result.reason
    assert result.cron_expression is None
    
def test_no_unsupported_service_directives():
    task = make_task()

    assert task.service.unsupported_directives == {}

    result = check_cron_compatibility(task)

    assert result.compatible is True
    assert result.cron_expression == "0 0 * * *"