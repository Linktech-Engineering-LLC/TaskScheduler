# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-10-01
 Modified: 2027-01-02
File: taskscheduler/systemd/parsers.py
Version: 1.0.0
Description: Systemd timer metadata and calendar expression parsing.
"""

import re
from pathlib import Path

from PythonTools.net import local_command, sudo_run

from .models import WEEKDAYS, CalendarSpec

CALENDAR_KEYWORDS = {
    "minutely": (["*"], ["*"], ["*"], [], ["*:*"]),
    "hourly": (["*"], ["*"], ["*"], [], ["*:00"]),
    "daily": (["*"], ["*"], ["*"], [], ["00:00"]),
    "weekly": (["*"], ["*"], ["*"], ["Mon"], ["00:00"]),
    "monthly": (["*"], ["*"], ["1"], [], ["00:00"]),
    "yearly": (["*"], ["1"], ["1"], [], ["00:00"]),
    "annually": (["*"], ["1"], ["1"], [], ["00:00"]),
}


WEEKDAY_PATTERN = re.compile(
    r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
    r"(?:\.\.(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun))?"
    r"(?:,(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
    r"(?:\.\.(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun))?)*$"
)


def get_timer_runtime_metadata(
    user: bool = True,
    sudo_password: str | None = None,
    logger=None,
) -> dict[str, dict[str, str]]:
    """
    Retrieve runtime metadata for systemd timers.
    """

    cmd = "systemctl "

    if user:
        cmd += "--user "

    cmd += "list-timers --all --no-pager --plain"

    out, _code, _err = (
        local_command(cmd, logger=logger)
        if user or sudo_password is None
        else sudo_run(
            cmd,
            sudo_password,
            logger=logger,
        ).as_tuple
    )

    if logger:
        logger.debug(
            f"[DEBUG]get_timer_runtime_metadata Results={out}"
        )

    metadata: dict[str, dict[str, str]] = {}

    for line in out.splitlines():
        parts = line.split()

        if len(parts) < 6:
            continue

        timer = parts[0]

        if not timer.endswith(".timer"):
            continue

        next_run = " ".join(parts[1:3])
        last_run = " ".join(parts[3:5])
        service = parts[5]

        state = (
            " ".join(parts[6:])
            if len(parts) > 6
            else ""
        )

        metadata[timer] = {
            "next": next_run,
            "last": last_run,
            "service": service,
            "state": state,
        }

    return metadata


def is_weekday_expression(value: str) -> bool:
    """
    Recognize complete weekday expressions.

    Examples:
        Mon
        Mon..Fri
        Mon,Wed,Fri
        Mon..Fri,Sun

    Partial matches are not accepted.
    """

    return WEEKDAY_PATTERN.fullmatch(value.strip()) is not None


def parse_oncalendar(expr: str) -> CalendarSpec:
    """
    Parse a systemd OnCalendar expression into CalendarSpec.

    Supports calendar keywords and separates weekday,
    date, and time components.

    This is a descriptive parser, not a strict validator
    for systemd-to-cron conversion.
    """

    raw = expr.strip()

    years: list[str] = []
    months: list[str] = []
    days: list[str] = []
    weekdays: list[str] = []
    times: list[str] = []

    #
    # Calendar keywords
    #
    if raw in CALENDAR_KEYWORDS:
        y, m, d, w, t = CALENDAR_KEYWORDS[raw]

        return CalendarSpec(
            raw=raw,
            years=y.copy(),
            months=m.copy(),
            days=d.copy(),
            weekdays=w.copy(),
            times=t.copy(),
        )

    #
    # Separate weekday, date, and time components
    #
    parts = raw.split()

    weekday_part: str | None = None
    date_part: str | None = None
    time_part: str | None = None

    for part in parts:

        if is_weekday_expression(part):
            weekday_part = part

        elif ":" in part:
            time_part = part

        else:
            date_part = part

    #
    # Weekdays
    #
    if weekday_part:
        weekdays = expand_field(weekday_part)

    #
    # Date
    #
    if date_part:
        date_fields = date_part.split("-")

        if len(date_fields) == 3:
            years = expand_field(date_fields[0])
            months = expand_field(date_fields[1])
            days = expand_field(date_fields[2])

    #
    # Time
    #
    if time_part:
        times = expand_field(time_part)

    return CalendarSpec(
        raw=raw,
        years=years,
        months=months,
        days=days,
        weekdays=weekdays,
        times=times,
    )


def expand_field(field: str) -> list[str]:
    """
    Expand supported list and range expressions.

    Unsupported expressions are preserved rather
    than silently converted.
    """

    field = field.strip()

    if field == "*":
        return ["*"]

    #
    # Comma-separated lists
    #
    if "," in field:
        values: list[str] = []

        for item in field.split(","):
            values.extend(expand_field(item))

        return values

    #
    # Ranges
    #
    if ".." in field:
        start, end = field.split("..", 1)

        return expand_range(
            start.strip(),
            end.strip(),
        )

    return [field]


def expand_range(
    start: str,
    end: str,
) -> list[str]:
    """
    Expand supported weekday and numeric ranges.

    Time ranges are preserved because their expansion
    requires additional scheduling semantics.
    """

    #
    # Weekday ranges
    #
    if start in WEEKDAYS and end in WEEKDAYS:
        start_index = WEEKDAYS.index(start)
        end_index = WEEKDAYS.index(end)

        if start_index <= end_index:
            return WEEKDAYS[
                start_index:end_index + 1
            ]

        return (
            WEEKDAYS[start_index:]
            + WEEKDAYS[:end_index + 1]
        )

    #
    # Numeric ranges
    #
    if start.isdigit() and end.isdigit():
        first = int(start)
        last = int(end)

        if first <= last:
            return [
                str(value)
                for value in range(first, last + 1)
            ]

    #
    # Preserve unsupported ranges
    #
    return [f"{start}..{end}"]


def summarize_calendar(
    spec: CalendarSpec,
) -> str:
    """
    Produce a readable calendar summary.
    """

    parts: list[str] = []

    if spec.weekdays:
        parts.append(
            f"Weekdays: {' '.join(spec.weekdays)}"
        )

    if spec.days and spec.days != ["*"]:
        parts.append(
            f"Days: {' '.join(spec.days)}"
        )

    if spec.months and spec.months != ["*"]:
        parts.append(
            f"Months: {' '.join(spec.months)}"
        )

    if spec.years and spec.years != ["*"]:
        parts.append(
            f"Years: {' '.join(spec.years)}"
        )

    if spec.times:
        parts.append(
            f"Times: {' '.join(spec.times)}"
        )

    return "\n".join(parts)


def find_dropins(
    name: str,
    logger=None,
) -> list[Path]:
    """
    Locate drop-in configuration files for a systemd unit.
    """

    dirs = [
        Path("/etc/systemd/user") / f"{name}.d",
        Path("/run/systemd/user") / f"{name}.d",
        Path("/usr/lib/systemd/user") / f"{name}.d",
    ]

    dropins: list[Path] = []

    for directory in dirs:
        if directory.exists():
            dropins.extend(
                sorted(directory.glob("*.conf"))
            )

    if logger:
        logger.debug(
            f"dropins for {name}: {dropins}"
        )

    return dropins