# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-19
 Modified: 2026-12-19
 File: tests/systemd/test_unit_integration.py
 Version: 1.0.0
 Description: Description of this module
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from TaskScheduler.systemd.builder import (
    build_service_unit,
    build_timer_unit,
    parse_systemd_unit,
)
from TaskScheduler.systemd.compatibility import (
    check_cron_compatibility,
)
from TaskScheduler.systemd.loader import load_systemd_task
from TaskScheduler.systemd.models import (
    SystemdScheduleDescriptor,
    SystemdTask,
)


@pytest.fixture
def unit_files(tmp_path: Path) -> tuple[Path, Path]:
    service_path = tmp_path / "example.service"
    timer_path = tmp_path / "example.timer"

    service_path.write_text(
        """
[Unit]
Description=Example scheduled task

[Service]
Type=oneshot
ExecStart=/usr/bin/true
""".strip() + "\n",
        encoding="utf-8",
    )

    timer_path.write_text(
        """
[Unit]
Description=Example timer

[Timer]
OnCalendar=Mon..Fri 08:30:00
Unit=example.service

[Install]
WantedBy=timers.target
""".strip() + "\n",
        encoding="utf-8",
    )

    return service_path, timer_path

def test_parse_and_build_units(unit_files):
    service_path, timer_path = unit_files

    parsed_service = parse_systemd_unit(service_path)
    parsed_timer = parse_systemd_unit(timer_path)

    service = build_service_unit(
        "example.service",
        parsed_service,
        parsed_service.sections["Service"],
    )

    timer = build_timer_unit(
        "example.timer",
        parsed_timer,
        parsed_timer.sections["Timer"],
    )

    assert service.type == "oneshot"
    assert service.exec_start == ["/usr/bin/true"]

    assert timer.on_calendar == [
        "Mon..Fri 08:30:00"
    ]

    assert timer.unit == "example.service"
    
def build_test_task(
    service_path: Path,
    timer_path: Path,
) -> SystemdTask:
    """
    Construct a SystemdTask from actual unit files.
    """

    parsed_service = parse_systemd_unit(service_path)
    parsed_timer = parse_systemd_unit(timer_path)

    service = build_service_unit(
        service_path.name,
        parsed_service,
        parsed_service.sections["Service"],
    )

    timer = build_timer_unit(
        timer_path.name,
        parsed_timer,
        parsed_timer.sections["Timer"],
    )

    schedule = SystemdScheduleDescriptor(
        calendar=timer.on_calendar,
        calendar_comments=[],
        monotonic={},
        monotonic_comments=[],
        accuracy_sec=timer.accuracy_sec,
        randomized_delay_sec=timer.randomized_delay_sec,
        persistent=timer.persistent,
        unit_state="enabled",
        load_state="loaded",
        fragment_path=timer_path,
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
    
def test_complete_compatible_task(unit_files):
    service_path, timer_path = unit_files

    task = build_test_task(
        service_path,
        timer_path,
    )

    assert task.name == "example.timer"
    assert task.timer.unit == "example.service"
    assert task.service.exec_start == ["/usr/bin/true"]

    result = check_cron_compatibility(task)

    assert result.compatible is True
    assert result.reason == ""
    assert result.cron_expression == (
        "30 8 * * 1,2,3,4,5"
    )
    
def test_complete_task_rejects_unsupported_service(
    unit_files,
):
    service_path, timer_path = unit_files

    service_path.write_text(
        service_path.read_text()
        + "ExecStartPre=/usr/bin/prepare\n",
        encoding="utf-8",
    )

    task = build_test_task(
        service_path,
        timer_path,
    )

    assert (
        "Service.ExecStartPre"
        in task.service.unsupported_directives
    )

    result = check_cron_compatibility(task)

    assert result.compatible is False
    assert "ExecStartPre" in result.reason

def test_loader_compatible_task(unit_files):
    service_path, timer_path = unit_files

    parsed_timer = parse_systemd_unit(timer_path)

    timer = build_timer_unit(
        timer_path.name,
        parsed_timer,
        parsed_timer.sections["Timer"],
    )

    with (
        patch(
            "TaskScheduler.systemd.loader.resolve_unit_path",
            return_value=service_path,
        ),
        patch(
            "TaskScheduler.systemd.loader.find_dropins",
            return_value=[],
        ),
        patch(
            "TaskScheduler.systemd.loader.get_systemctl_show",
            return_value={
                "UnitFileState": "enabled",
                "LoadState": "loaded",
            },
        ),
    ):
        task = load_systemd_task(
            timer=timer,
            user=True,
            sudo_password=None,
        )

    assert task is not None

    assert task.timer.name == "example.timer"
    assert task.service.name == "example.service"

    assert task.timer.on_calendar == [
        "Mon..Fri 08:30:00"
    ]

    assert task.service.exec_start == [
        "/usr/bin/true"
    ]

    result = check_cron_compatibility(task)

    assert result.compatible is True
    assert result.cron_expression == (
        "30 8 * * 1,2,3,4,5"
    )
    