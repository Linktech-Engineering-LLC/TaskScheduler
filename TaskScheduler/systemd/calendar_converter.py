# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: TaskScheduler/systemd/calendar_converter.py
Version: 1.0.0
Description: Strict systemd calendar to cron conversion.
"""

import re

from .models import WEEKDAYS
from .parsers import is_weekday_expression

WEEKDAY_NUMBERS = {
    day: str(index % 7)
    for index, day in enumerate(WEEKDAYS, start=1)
}

KEYWORD_CRON = {
    "minutely": "* * * * *",
    "hourly": "0 * * * *",
    "daily": "0 0 * * *",
    "weekly": "0 0 * * 1",
    "monthly": "0 0 1 * *",
    "yearly": "0 0 1 1 *",
    "annually": "0 0 1 1 *",
}

DATE_PATTERN = re.compile(
    r"^(\*|\d{4})-"
    r"(\*|\d{1,2})-"
    r"(\*|\d{1,2})$"
)

TIME_PATTERN = re.compile(
    r"^(\*|\d{1,2}):"
    r"(\*|\d{1,2})"
    r"(?::(\d{1,2}))?$"
)


def _numeric_field(
    value: str,
    minimum: int,
    maximum: int,
) -> str | None:

    if value == "*":
        return "*"

    if not value.isdigit():
        return None

    number = int(value)

    if not minimum <= number <= maximum:
        return None

    return str(number)


def _weekdays_to_cron(
    expression: str,
) -> str | None:

    if not is_weekday_expression(expression):
        return None

    selected: set[str] = set()

    for item in expression.split(","):

        if ".." in item:
            start, end = item.split("..", 1)

            first = WEEKDAYS.index(start)
            last = WEEKDAYS.index(end)

            # Do not assume wraparound range semantics.
            if first > last:
                return None

            selected.update(
                WEEKDAYS[first:last + 1]
            )

        else:
            selected.add(item)

    if len(selected) == 7:
        return "*"

    return ",".join(
        WEEKDAY_NUMBERS[day]
        for day in WEEKDAYS
        if day in selected
    )


def calendar_to_cron(
    expression: str,
) -> str | None:
    """
    Convert a supported OnCalendar expression to five-field cron.

    Return None when exact translation is unsupported.

    This function validates the original expression rather
    than relying on the descriptive CalendarSpec parser.
    """

    raw = expression.strip()

    if raw in KEYWORD_CRON:
        return KEYWORD_CRON[raw]

    parts = raw.split()

    if not parts or len(parts) > 3:
        return None

    weekday = "*"
    date = "*-*-*"
    time = "00:00:00"

    index = 0

    # Optional weekday expression.
    if is_weekday_expression(parts[0]):
        weekday = parts[0]
        index += 1

    remaining = parts[index:]

    if len(remaining) == 2:
        date, time = remaining

    elif len(remaining) == 1:
        if ":" in remaining[0]:
            time = remaining[0]
        else:
            date = remaining[0]
        
    elif len(remaining) > 2:
        return None

    date_match = DATE_PATTERN.fullmatch(date)

    if date_match is None:
        return None

    year, month, day = date_match.groups()

    # Standard cron has no year field.
    if year != "*":
        return None

    month_field = _numeric_field(month, 1, 12)
    day_field = _numeric_field(day, 1, 31)

    if month_field is None or day_field is None:
        return None

    time_match = TIME_PATTERN.fullmatch(time)

    if time_match is None:
        return None

    hour, minute, second = time_match.groups()

    # Cron cannot represent nonzero seconds.
    if second is not None and int(second) != 0:
        return None

    hour_field = _numeric_field(hour, 0, 23)
    minute_field = _numeric_field(minute, 0, 59)

    if hour_field is None or minute_field is None:
        return None

    weekday_field = "*"

    if weekday != "*":
        result = _weekdays_to_cron(weekday)

        if result is None:
            return None

        weekday_field = result

    # systemd combines weekday and day-of-month constraints.
    # Standard cron does not preserve that intersection.
    if day_field != "*" and weekday_field != "*":
        return None

    return (
        f"{minute_field} "
        f"{hour_field} "
        f"{day_field} "
        f"{month_field} "
        f"{weekday_field}"
    )