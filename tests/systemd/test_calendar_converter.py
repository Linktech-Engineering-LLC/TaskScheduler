# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: tests/systemd/test_calendar_converter.py
Version: 1.0.0
Description: Tests for systemd-to-cron calendar conversion.
"""

import pytest

from TaskScheduler.systemd.calendar_converter import (
    calendar_to_cron,
)


@pytest.mark.parametrize(
    "expression, expected",
    [
        # Calendar keywords
        ("minutely", "* * * * *"),
        ("hourly", "0 * * * *"),
        ("daily", "0 0 * * *"),
        ("weekly", "0 0 * * 1"),
        ("monthly", "0 0 1 * *"),
        ("yearly", "0 0 1 1 *"),
        ("annually", "0 0 1 1 *"),

        # Daily schedules
        ("*-*-* 00:00:00", "0 0 * * *"),
        ("*-*-* 12:30:00", "30 12 * * *"),
        ("*-*-* 23:59:00", "59 23 * * *"),

        # Weekdays
        ("Mon 08:00", "0 8 * * 1"),
        ("Fri 17:30", "30 17 * * 5"),
        ("Sun 09:15", "15 9 * * 0"),

        # Weekday ranges
        (
            "Mon..Fri 08:30",
            "30 8 * * 1,2,3,4,5",
        ),
        (
            "Sat..Sun 10:00",
            "0 10 * * 6,0",
        ),

        # Weekday lists
        (
            "Mon,Wed,Fri 09:00",
            "0 9 * * 1,3,5",
        ),
        (
            "Tue,Thu 14:45",
            "45 14 * * 2,4",
        ),

        # Monthly schedules
        ("*-*-01 00:00", "0 0 1 * *"),
        ("*-*-15 12:00", "0 12 15 * *"),
        ("*-*-31 23:59", "59 23 31 * *"),

        # Annual schedules
        ("*-01-01 00:00", "0 0 1 1 *"),
        ("*-12-25 09:00", "0 9 25 12 *"),

        # Explicit zero seconds
        ("*-*-* 08:30:00", "30 8 * * *"),

        # Whitespace normalization
        ("  daily  ", "0 0 * * *"),
        ("Mon   08:30", "30 8 * * 1"),
    ],
)

def test_supported_calendar_expressions(
    expression,
    expected,
):
    assert calendar_to_cron(expression) == expected
@pytest.mark.parametrize(
    "expression",
    [
        # Empty or invalid
        "",
        "invalid",
        "MondayXYZ",

        # Year restrictions
        "2026-01-01 00:00",
        "2027-12-25 09:00",

        # Invalid dates
        "*-00-01 00:00",
        "*-13-01 00:00",
        "*-01-00 00:00",
        "*-01-32 00:00",

        # Invalid times
        "*-*-* 24:00",
        "*-*-* 12:60",
        "*-*-* 12:00:60",

        # Second-level precision
        "*-*-* 12:00:01",
        "*-*-* 12:30:15",

        # Unsupported weekday expressions
        "Mon..Invalid 08:00",
        "Fri..Mon 08:00",

        # Weekday and day-of-month intersection
        "Mon *-*-01 08:00",
        "Fri *-12-25 09:00",

        # Unsupported calendar syntax
        "*-*-* 08:00..10:00",
        "*-*-* 08:00:00/2",
        "Mon *-*-* 08:00 UTC",
        "*-*-* 08:00:00 UTC",
    ],
)

def test_unsupported_calendar_expressions(
    expression,
):
    assert calendar_to_cron(expression) is None

@pytest.mark.parametrize(
    "expression",
    [
        "Funday 08:00",
        "MonXYZ 08:00",
        "XYZMon 08:00",
        "Mon..Funday 08:00",
    ],
)
def test_invalid_weekdays_rejected(expression):
    assert calendar_to_cron(expression) is None
