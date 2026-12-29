# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-29
 Modified: 2026-12-29
 File: TaskScheduler/systemd/schedule_converter.py
 Version: 1.0.0
 Description: Convert shared schedule selections into systemd calendar expressions.
"""

from TaskScheduler.models import ScheduleSelection

WEEKDAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


def _field(value: str, width: int = 0) -> str:
    """Format a comma-separated numeric selection."""
    if value == "*":
        return "*"

    if not value:
        raise ValueError("Schedule selection contains an empty field.")

    values = [int(item.strip()) for item in value.split(",")]

    if width:
        return ",".join(f"{item:0{width}d}" for item in values)

    return ",".join(str(item) for item in values)


def _weekdays(value: str) -> str:
    """Convert cron weekday numbers to systemd weekday names."""
    if value == "*":
        return ""

    if not value:
        raise ValueError("Weekday selection is empty.")

    return ",".join(
        WEEKDAYS[int(day.strip())]
        for day in value.split(",")
    )


def schedule_to_oncalendar(
    schedule: ScheduleSelection,
) -> list[str]:
    """Convert a shared schedule selection to systemd expressions."""

    month = _field(schedule.month, 2)
    day = _field(schedule.dom, 2)
    hour = _field(schedule.hour, 2)
    minute = _field(schedule.minute, 2)
    weekday = _weekdays(schedule.dow)

    time = f"{hour}:{minute}:00"
    date = f"*-{month}-{day}"

    dom_restricted = schedule.dom != "*"
    dow_restricted = schedule.dow != "*"

    if dom_restricted and dow_restricted:
        return [
            f"{date} {time}",
            f"{weekday} *-{month}-* {time}",
        ]

    if dow_restricted:
        return [f"{weekday} {date} {time}"]

    return [f"{date} {time}"]