# Systemd Schedule Converter

**Title:** Systemd Schedule Converter  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** TaskScheduler.models.ScheduleSelection, systemd  
**Source:** `TaskScheduler/systemd/schedule_converter.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Field Formatting](#5-field-formatting)
6. [Schedule Conversion Workflow](#6-schedule-conversion-workflow)
7. [Day-of-Month and Weekday Semantics](#7-day-of-month-and-weekday-semantics)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Schedule Converter module translates a shared
`ScheduleSelection` into one or more systemd `OnCalendar` expressions.

It formats numeric date and time selections, converts cron weekday
numbers to systemd weekday abbreviations, and accounts for the
OR relationship between restricted day-of-month and day-of-week
fields in conventional cron scheduling.

The module returns expression strings. It does not create or modify
systemd unit files, execute commands, or install timers.

---

## 2. Purpose

The module provides a narrow conversion boundary between TaskScheduler's
shared scheduling model and systemd timer calendar syntax.

Its responsibilities include:

* Formatting comma-separated numeric selections
* Applying two-digit formatting to month, day, hour, and minute values
* Converting weekday numbers into systemd weekday names
* Constructing date and time fragments
* Emitting one or two `OnCalendar` expressions as required
* Rejecting empty selections in the formatting helpers

It does not validate the complete scheduling model or guarantee
that every possible input is a valid systemd calendar expression.

---

## 3. Architecture

### 3.1 Conversion Flow

The public `schedule_to_oncalendar()` function reads a
`ScheduleSelection`, formats its fields through `_field()` and
`_weekdays()`, then selects the appropriate output branch based
on whether day-of-month and weekday are restricted.

The result is a `list[str]` suitable for subsequent systemd timer
configuration processing.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `TaskScheduler.models.ScheduleSelection` | Shared schedule input model |
| `WEEKDAYS` | Weekday-number translation table |
| Python built-ins | Numeric conversion, formatting, and string assembly |

The module does not import PySide6, PythonTools, or a systemd
command execution utility.

### 3.3 Design Principle

Conversion must preserve the intended scheduling relationship
between day-of-month and weekday selections rather than simply
combining every field into one calendar expression.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `WEEKDAYS` | Maps indexes 0 through 6 to Sunday through Saturday |
| `_field()` | Formats numeric selections |
| `_weekdays()` | Translates weekday numbers |
| `schedule_to_oncalendar()` | Constructs systemd calendar expressions |

### 4.2 WEEKDAYS

```python
WEEKDAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
```

The tuple uses Sunday as index zero. It is distinct from the
Monday-first `WEEKDAYS` list defined in `systemd/models.py`.

### 4.3 _field()

```python
def _field(value: str, width: int = 0) -> str:
```

Returns `*` unchanged, rejects an empty string, or parses a
comma-separated sequence of integers. If `width` is nonzero,
each integer is zero-padded to at least that width.

### 4.4 _weekdays()

```python
def _weekdays(value: str) -> str:
```

Returns an empty string for `*`, rejects an empty string,
or maps comma-separated numeric indexes through `WEEKDAYS`.

### 4.5 schedule_to_oncalendar()

```python
def schedule_to_oncalendar(schedule: ScheduleSelection) -> list[str]:
```

Formats the `month`, `dom`, `hour`, `minute`, and `dow` fields
of the supplied schedule and returns one or two calendar strings.

---

## 5. Field Formatting

### 5.1 Numeric Selection Formatting

The public converter calls `_field()` with width two for:

| Schedule field | Result component |
| --* | --* |
| `schedule.month` | Month |
| `schedule.dom` | Day of month |
| `schedule.hour` | Hour |
| `schedule.minute` | Minute |

Examples:

```python
_field("3", 2)       # "03"
_field("1,12", 2)    # "01,12"
_field("*", 2)       # "*"
_field("07, 9", 2)   # "07,09"
```

Integer conversion removes leading zeros before formatting.
No numeric range checks are performed here.

### 5.2 Weekday Translation

The converter interprets numeric weekday selections using
Sunday = 0 through Saturday = 6.

```python
_weekdays("0")       # "Sun"
_weekdays("1,3,5")   # "Mon,Wed,Fri"
_weekdays("*")       # ""
```

### 5.3 Date and Time Assembly

The implementation constructs:

```python
time = f"{hour}:{minute}:00"
date = f"*-{month}-{day}"
```

Seconds are always `00`. The year is always unrestricted (`*`).

---

## 6. Schedule Conversion Workflow

### 6.1 Input

The function accepts a `ScheduleSelection` with these accessed fields:

* `month`
* `dom`
* `hour`
* `minute`
* `dow`

The converter does not access a seconds or year field.

### 6.2 Formatting

All four numeric fields are formatted through `_field(..., 2)`.
The weekday field is translated through `_weekdays()`.

### 6.3 Restriction Detection

```python
dom_restricted = schedule.dom != "*"
dow_restricted = schedule.dow != "*"
```

Restriction detection compares the original field strings,
not the formatted results.

### 6.4 Output Selection

The function follows three branches:

1. Both day-of-month and weekday restricted: return two expressions.
2. Only weekday restricted: return one expression containing weekday.
3. Otherwise: return one date/time expression.

The function preserves the order of generated expressions.

### 6.5 Unrestricted Example

For month `*`, day-of-month `*`, weekday `*`, hour `8`,
and minute `30`, the result is:

```python
["*-*-* 08:30:00"]
```

### 6.6 Weekday-Only Example

For month `*`, day-of-month `*`, weekday `1,3,5`, hour `9`,
and minute `0`, the result is:

```python
["Mon,Wed,Fri *-*-* 09:00:00"]
```

### 6.7 Day-of-Month-Only Example

For month `*`, day-of-month `15`, weekday `*`, hour `12`,
and minute `0`, the result is:

```python
["*-*-15 12:00:00"]
```

---

## 7. Day-of-Month and Weekday Semantics

### 7.1 Cron OR Behavior

When both day-of-month and day-of-week are restricted,
conventional cron scheduling matches either day condition.

For example, a selection for the 15th of each month and
Mondays should trigger on either condition, not only on
Mondays that are also the 15th.

### 7.2 Two-Expression Strategy

The implementation generates:

```python
return [
    f"{date} {time}",
    f"{weekday} *-{month}-* {time}",
]
```

The first expression preserves the selected day of month.
The second preserves the selected weekday, while leaving the
day of month unrestricted. Both retain the selected month and time.

### 7.3 Example

For month `6`, day-of-month `15`, weekday `1`, hour `8`,
and minute `30`, the result is:

```python
[
    "*-06-15 08:30:00",
    "Mon *-06-* 08:30:00",
]
```

These expressions represent the union of the two day conditions.

### 7.4 Potential Overlap

A date satisfying both expressions may match twice. The converter
does not deduplicate overlapping calendar matches or define how
the systemd timer runtime handles coincident triggers.

---

## 8. Implementation Considerations

### 8.1 Input Validation

`_field()` and `_weekdays()` reject empty strings but do not perform
complete schedule validation. Numeric values are converted with
`int()`, so malformed values raise `ValueError`.

### 8.2 Weekday Bounds

`_weekdays()` indexes directly into the seven-element tuple.
Indexes outside the supported range may raise `IndexError`;
negative indexes may select unintended weekdays using Python's
negative indexing behavior.

### 8.3 Unsupported Syntax

Range (`-`), step (`/`), and other non-integer expressions are not
supported by these helpers. They may fail during integer conversion.

### 8.4 Numeric Bounds

The module does not check month, day, hour, or minute ranges.
Values can be formatted even if they are invalid for systemd.

### 8.5 Whitespace and Wildcards

Only the exact string `*` is recognized as a wildcard.
Whitespace around numeric list items is stripped, but whitespace
around a wildcard is not normalized before comparison.

### 8.6 Duplicate Selections

The converter does not remove repeated values in comma-separated
fields or deduplicate generated calendar expressions.

### 8.7 Seconds and Years

Seconds are fixed at `00`, and years are unrestricted.
The converter does not represent schedules with other second
values or year constraints.

### 8.8 Round-Trip Fidelity

The module only converts from a shared selection to systemd
expressions. It does not parse expressions back into a selection
or verify a round trip.

### 8.9 Downstream Validation

Generated strings should be validated by the appropriate
systemd-aware component before being persisted or installed.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Formatting supported numeric schedule selections
* Translating weekday indexes
* Constructing systemd calendar strings
* Preserving cron OR semantics for dual day restrictions
* Returning ordered expression lists

### 9.2 Excluded Responsibilities

* ScheduleSelection construction
* Complete field validation
* Systemd calendar parsing
* Timer or service model construction
* Unit-file serialization
* Unit installation or lifecycle management
* Runtime metadata discovery
* GUI presentation

### 9.3 Relationship to Other Components

The shared `ScheduleSelection` model supplies the input.
The resulting strings may be consumed by timer model builders,
editors, or persistence components. The converter does not
invoke those components itself.

---

## 10. Architectural Invariants

### 10.1 Pure Conversion

Conversion shall not execute commands or modify systemd units.

### 10.2 Shared Input Model

The public interface shall consume `ScheduleSelection`.

### 10.3 List-Based Output

The public interface shall return a list of calendar strings.

### 10.4 Wildcard Preservation

An exact numeric wildcard `*` shall remain unrestricted.

### 10.5 Weekday Mapping

Weekday indexes shall follow the defined Sunday-first tuple.

### 10.6 Numeric Formatting

Supported numeric selections shall be formatted consistently
with two-digit minimum width in the public converter.

### 10.7 Fixed Seconds

Generated times shall use seconds value `00`.

### 10.8 Unrestricted Year

Generated date expressions shall use an unrestricted year.

### 10.9 Single-Expression Default

When both day fields are not restricted, conversion shall
produce a single expression.

### 10.10 Dual-Day OR Semantics

When both day fields are restricted, conversion shall produce
separate day-of-month and weekday expressions.

### 10.11 Month Constraint Preservation

Both expressions in a dual-day result shall retain the
selected month constraint.

### 10.12 Time Constraint Preservation

All expressions in one result shall retain the same selected time.

### 10.13 Stable Output Order

The day-of-month expression shall precede the weekday expression
when both are generated.

### 10.14 No Implicit Deduplication

The converter shall not silently remove repeated selections.

### 10.15 Explicit Failure on Unsupported Input

Unsupported numeric syntax shall not be silently interpreted
as a different schedule.

### 10.16 Validation Separation

Formatting shall not be treated as complete systemd validation.

### 10.17 No Implicit Persistence

Returning expressions shall not install or save a timer.

### 10.18 No Automatic Round Trip

Conversion shall not imply reverse conversion or lossless
round-trip support.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* Parsers.md
* CalendarConverter.md
* Compatibility.md
* Builder.md
* Loader.md

Additional related documents should be linked as their
corresponding modules are documented.

---