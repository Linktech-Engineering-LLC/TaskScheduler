# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: tests/systemd/test_calendar_parser.py
Version: 1.0.0
Description: Tests for systemd calendar weekday parsing.
"""

import pytest

from TaskScheduler.systemd.parsers import (
    expand_field,
    expand_range,
    is_weekday_expression,
    parse_oncalendar,
)


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("Mon", True),
        ("Fri", True),
        ("Sun", True),
        ("Mon,Wed,Fri", True),
        ("Mon..Fri", True),
        ("Fri..Mon", True),
        ("Mon..Fri,Sun", True),
        ("Mon,Wed..Fri", True),
        ("Monday", False),
        ("MonXYZ", False),
        ("XYZMon", False),
        ("Mon..Invalid", False),
        ("Mon,Funday", False),
        ("", False),
    ],
)
def test_weekday_recognition(expression, expected):
    assert is_weekday_expression(expression) is expected


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("Mon", ["Mon"]),
        ("Mon,Wed,Fri", ["Mon", "Wed", "Fri"]),
        (
            "Mon..Fri",
            ["Mon", "Tue", "Wed", "Thu", "Fri"],
        ),
        (
            "Mon..Fri,Sun",
            ["Mon", "Tue", "Wed", "Thu", "Fri", "Sun"],
        ),
        (
            "Mon,Wed..Fri",
            ["Mon", "Wed", "Thu", "Fri"],
        ),
    ],
)
def test_expand_weekday_fields(expression, expected):
    assert expand_field(expression) == expected


@pytest.mark.parametrize(
    "start, end, expected",
    [
        (
            "Mon",
            "Fri",
            ["Mon", "Tue", "Wed", "Thu", "Fri"],
        ),
        (
            "Fri",
            "Mon",
            ["Fri", "Sat", "Sun", "Mon"],
        ),
        (
            "Sun",
            "Tue",
            ["Sun", "Mon", "Tue"],
        ),
        (
            "Wed",
            "Wed",
            ["Wed"],
        ),
    ],
)
def test_expand_weekday_ranges(start, end, expected):
    assert expand_range(start, end) == expected


@pytest.mark.parametrize(
    "expression, expected_weekdays",
    [
        (
            "Mon..Fri *-*-* 08:30:00",
            ["Mon", "Tue", "Wed", "Thu", "Fri"],
        ),
        (
            "Mon,Wed,Fri *-*-* 12:00:00",
            ["Mon", "Wed", "Fri"],
        ),
        (
            "Mon..Fri,Sun *-*-* 09:00:00",
            ["Mon", "Tue", "Wed", "Thu", "Fri", "Sun"],
        ),
        (
            "Fri..Mon *-*-* 06:00:00",
            ["Fri", "Sat", "Sun", "Mon"],
        ),
        (
            "weekly",
            ["Mon"],
        ),
        (
            "daily",
            [],
        ),
    ],
)
def test_parse_oncalendar_weekdays(
    expression,
    expected_weekdays,
):
    spec = parse_oncalendar(expression)

    assert spec.weekdays == expected_weekdays


def test_parse_oncalendar_complete_expression():
    spec = parse_oncalendar(
        "Mon..Fri *-*-* 08:30:00"
    )

    assert spec.raw == "Mon..Fri *-*-* 08:30:00"
    assert spec.years == ["*"]
    assert spec.months == ["*"]
    assert spec.days == ["*"]
    assert spec.weekdays == [
        "Mon",
        "Tue",
        "Wed",
        "Thu",
        "Fri",
    ]
    assert spec.times == ["08:30:00"]


def test_time_range_is_preserved():
    assert expand_field("03:15..05:45") == [
        "03:15..05:45"
    ]

