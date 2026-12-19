# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: TaskScheduler/systemd/compatibility.py
Version: 1.0.0
Description: Systemd-to-cron compatibility checking.
"""

from .calendar_converter import calendar_to_cron
from .models import CronCompatibility, SystemdTask

UNSUPPORTED_SERVICE_DIRECTIVES = {
    "ExecStartPre",
    "ExecStartPost",
    "ExecCondition",
    "ExecStop",
    "ExecStopPost",
    "Restart",
    "Requires",
    "Wants",
    "After",
    "Before",
    "ConditionPathExists",
    "AssertPathExists",
    "RootDirectory",
    "RootImage",
    "PrivateNetwork",
}
def check_cron_compatibility(
    task: SystemdTask,
) -> CronCompatibility:

    timer = task.timer
    service = task.service
    schedule = task.schedule

    if task.service.unsupported_directives:
        directive = next(
            iter(task.service.unsupported_directives)
        )

        return CronCompatibility(
            False,
            f"Unsupported service directive: {directive}",
        )

    if schedule.monotonic:
        return CronCompatibility(
            False,
            "Monotonic timers are not cron-compatible.",
        )

    if not timer.on_calendar:
        return CronCompatibility(
            False,
            "Timer has no OnCalendar schedule.",
        )

    if len(timer.on_calendar) != 1:
        return CronCompatibility(
            False,
            "Multiple calendar expressions are unsupported.",
        )

    if schedule.randomized_delay_sec not in (
        None, "", "0", "0s"
    ):
        return CronCompatibility(
            False,
            "Randomized execution delays are unsupported.",
        )

    if schedule.persistent:
        return CronCompatibility(
            False,
            "Persistent timer behavior cannot be preserved.",
        )

    expression = calendar_to_cron(
        timer.on_calendar[0]
    )

    if expression is None:
        return CronCompatibility(
            False,
            "Calendar expression cannot be represented in cron.",
        )

    if len(service.exec_start) != 1:
        return CronCompatibility(
            False,
            "Exactly one ExecStart command is required.",
        )

    if service.type not in (None, "oneshot"):
        return CronCompatibility(
            False,
            "Unsupported service type.",
        )

    if service.user or service.group:
        return CronCompatibility(
            False,
            "User/Group conversion is unsupported.",
        )

    if service.working_directory:
        return CronCompatibility(
            False,
            "WorkingDirectory conversion is unsupported.",
        )

    if service.environment:
        return CronCompatibility(
            False,
            "Environment conversion is unsupported.",
        )
    for directive in UNSUPPORTED_SERVICE_DIRECTIVES:
        if task.service.unsupported_directives.get(directive):
            return CronCompatibility(
                False,
                f"Unsupported service directive: {directive}",
            )
        
    return CronCompatibility(
        compatible=True,
        cron_expression=expression,
    )