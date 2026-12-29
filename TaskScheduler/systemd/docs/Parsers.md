# Systemd Parsers

**Title:** Systemd Parsers  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/parsers.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Calendar Expression Parsing](#5-calendar-expression-parsing)
6. [Runtime Metadata Collection](#6-runtime-metadata-collection)
7. [Drop-in Discovery](#7-drop-in-discovery)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Parsers module interprets selected systemd calendar expressions,
collects timer runtime information, and discovers unit drop-in configuration paths.

It produces `CalendarSpec` objects, human-readable schedule summaries,
string-based runtime metadata, and lists of filesystem paths.

Calendar parsing is descriptive, not a complete systemd calendar validator
or systemd-to-cron converter.

---

## 2. Purpose

The module provides reusable operations for:

* Recognizing predefined calendar keywords and weekday expressions
* Separating date, time, and weekday components
* Expanding supported comma-separated lists and ranges
* Preserving unsupported ranges rather than guessing their meaning
* Summarizing parsed calendar components
* Retrieving timer metadata through `systemctl list-timers`
* Locating `.conf` drop-ins in configured search directories

Parsing, runtime discovery, and drop-in discovery are separate responsibilities.

---

## 3. Architecture

### 3.1 Processing Paths

Calendar processing follows `parse_oncalendar()` through
`is_weekday_expression()`, `expand_field()`, and `expand_range()` to produce
`CalendarSpec`. `summarize_calendar()` consumes that model.

Runtime discovery uses `local_command()` or `sudo_run()` and processes
text output into a timer-keyed dictionary.

Drop-in discovery uses `Path` and `glob()` to return matching paths.

These three paths operate independently.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `re` | Compiles and matches weekday syntax |
| `Path` | Represents drop-in file paths |
| `PythonTools.net.local_command` | Local command execution |
| `PythonTools.net.sudo_run` | Privileged command execution |
| `WEEKDAYS` | Weekday ordering for range expansion |
| `CalendarSpec` | Structured parsed calendar representation |

### 3.3 Design Principle

Recognizing syntax is distinct from validating a schedule's meaning.
A successfully constructed `CalendarSpec` does not establish that systemd
will accept the expression or that cron can represent it.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `CALENDAR_KEYWORDS` | Maps seven exact aliases to calendar components |
| `WEEKDAY_PATTERN` | Recognizes supported weekday syntax |
| `get_timer_runtime_metadata()` | Collects textual timer metadata |
| `is_weekday_expression()` | Tests a complete weekday expression |
| `parse_oncalendar()` | Produces a `CalendarSpec` |
| `expand_field()` | Expands comma lists and ranges |
| `expand_range()` | Expands weekday and ascending numeric ranges |
| `summarize_calendar()` | Formats nonempty calendar components |
| `find_dropins()` | Finds matching drop-in paths |

### 4.2 CALENDAR_KEYWORDS

```python
CALENDAR_KEYWORDS = {
    "minutely": (["*"], ["*"], ["*"], [], ["*:*"]),
    "hourly": (["*"], ["*"], ["*"], [], ["*:00"]),
    "daily": (["*"], ["*"], ["*"], [], ["00:00"]),
    "weekly": (["*"], ["*"], ["*"], ["Mon"], ["00:00"]),
    "monthly": (["*"], ["*"], ["1"], [], ["00:00"]),
    "yearly": (["*"], ["1"], ["1"], [], ["00:00"]),
    "annually": (["*"], ["1"], ["1"], [], ["00:00"]),
}
```

Each tuple contains years, months, days, weekdays, and times.
Keyword lookup is case-sensitive. The parser copies each component list
when constructing the returned model.

### 4.3 WEEKDAY_PATTERN

The compiled expression recognizes weekday abbreviations, inclusive
`..` ranges, and comma-separated combinations. Examples include:

```text
Mon
Mon..Fri
Mon,Wed,Fri
Mon..Fri,Sun
```

Matching is case-sensitive and requires the entire stripped string.

### 4.4 get_timer_runtime_metadata()

```python
def get_timer_runtime_metadata(
    user: bool = True,
    sudo_password: str | None = None,
    logger=None,
) -> dict[str, dict[str, str]]:
```

Runs `systemctl list-timers --all --no-pager --plain`, optionally with
`--user`, and attempts to extract metadata from whitespace-separated output.

### 4.5 is_weekday_expression()

```python
def is_weekday_expression(value: str) -> bool:
```

Strips surrounding whitespace and returns whether
`WEEKDAY_PATTERN.fullmatch()` succeeds.

### 4.6 parse_oncalendar()

```python
def parse_oncalendar(expr: str) -> CalendarSpec:
```

Recognizes exact keywords or separates whitespace-delimited weekday,
date, and time components. It is not a strict grammar validator.

### 4.7 expand_field()

```python
def expand_field(field: str) -> list[str]:
```

Strips whitespace, handles `*`, recursively expands comma lists,
and delegates `..` ranges to `expand_range()`.

### 4.8 expand_range()

```python
def expand_range(start: str, end: str) -> list[str]:
```

Expands weekday ranges, including wraparound, and ascending numeric
ranges. Other ranges are returned as one `start..end` string.

### 4.9 summarize_calendar()

```python
def summarize_calendar(spec: CalendarSpec) -> str:
```

Returns newline-separated labels for populated weekday, day, month,
year, and time components. Wildcard-only date fields are omitted.

### 4.10 find_dropins()

```python
def find_dropins(name: str, logger=None) -> list[Path]:
```

Searches three fixed user-unit directories for `*.conf` paths.
It does not parse or merge the files.

---

## 5. Calendar Expression Parsing

### 5.1 Keyword Recognition

`parse_oncalendar()` strips the input and tests exact membership in
`CALENDAR_KEYWORDS` before general parsing.

```python
spec = parse_oncalendar("daily")
# years=["*"], months=["*"], days=["*"], weekdays=[], times=["00:00"]
```

### 5.2 Component Classification

For non-keywords, `raw.split()` produces tokens. Each token is classified:

1. As weekday if `is_weekday_expression()` succeeds.
2. Otherwise as time if it contains `:`.
3. Otherwise as date.

Only one token per category is retained. Later tokens of the same category
overwrite earlier ones.

### 5.3 Date and Time Extraction

A date token must split into exactly three fields on `-` to populate
years, months, and days. Each field passes through `expand_field()`.
A time token passes through `expand_field()` without clock-range validation.

### 5.4 Comma Lists

```python
expand_field("Mon,Wed,Fri")
# ["Mon", "Wed", "Fri"]
```

Recursive expansion preserves duplicates and input order.

### 5.5 Weekday Ranges

```python
expand_range("Mon", "Fri")
# ["Mon", "Tue", "Wed", "Thu", "Fri"]

expand_range("Fri", "Mon")
# ["Fri", "Sat", "Sun", "Mon"]
```

The `WEEKDAYS` list defines the order.

### 5.6 Numeric Ranges

```python
expand_range("1", "5")
# ["1", "2", "3", "4", "5"]
```

Only digit-only endpoints with `first <= last` expand. No size limit
is enforced. Descending numeric ranges remain unexpanded.

### 5.7 Unsupported Ranges

```python
expand_range("10:00", "12:00")
# ["10:00..12:00"]
```

The parser preserves the expression rather than inventing time semantics.

### 5.8 Calendar Summaries

```python
spec = parse_oncalendar("Mon..Fri *-*-* 08:00")
print(summarize_calendar(spec))
```

Output:

```text
Weekdays: Mon Tue Wed Thu Fri
Times: 08:00
```

The summary is descriptive; it does not certify schedule validity.

### 5.9 Empty Components

Missing or unrecognized components may remain empty lists. The parser
does not report validation errors for these conditions.

---

## 6. Runtime Metadata Collection

### 6.1 Commands

User scope:

```bash
systemctl --user list-timers --all --no-pager --plain
```

System scope:

```bash
systemctl list-timers --all --no-pager --plain
```

### 6.2 Execution Selection

| Condition | Execution |
| --* | --* |
| `user=True` | `local_command()` |
| `user=False`, `sudo_password is None` | `local_command()` |
| `user=False`, password supplied | `sudo_run(...).as_tuple` |

Unlike `loader.py`, this function chooses its command runner directly.

### 6.3 Actual Extraction Logic

The implementation splits each output line on whitespace, rejects lines
with fewer than six fields, and requires `parts[0]` to end in `.timer`.

For accepted lines it assigns:

```python
timer = parts[0]
next_run = " ".join(parts[1:3])
last_run = " ".join(parts[3:5])
service = parts[5]
state = " ".join(parts[6:]) if len(parts) > 6 else ""
```

It returns entries shaped as:

```python
metadata[timer] = {
    "next": next_run,
    "last": last_run,
    "service": service,
    "state": state,
}
```

**Important:** This describes the code, not a verified interpretation
of standard `systemctl list-timers` columns. Standard output commonly
places NEXT, LEFT, LAST, PASSED, UNIT, and ACTIVATES in that order.
The first field therefore may not be the timer name. The extraction
logic requires testing against actual command output before its results
can be trusted.

### 6.4 Exit Status and Empty Results

The function captures `out`, `code`, and `err` but does not inspect
`code` or `err`. Empty output or unmatched lines produce `{}`.
No timestamp conversion occurs.

---

## 7. Drop-in Discovery

### 7.1 Search Paths

The function constructs these directories:

```text
/etc/systemd/user/<unit>.d
/run/systemd/user/<unit>.d
/usr/lib/systemd/user/<unit>.d
```

`<unit>` is the supplied `name`.

### 7.2 Selection and Ordering

For each existing directory, it appends:

```python
sorted(directory.glob("*.conf"))
```

Directories are traversed in the order listed above. There is no
final global sort, deduplication, or precedence resolution.

### 7.3 Scope Limitation

`find_dropins()` does not accept a `user` or system-scope argument.
It does not search `/etc/systemd/system`, `/run/systemd/system`,
`/usr/lib/systemd/system`, or the current user's home-directory
unit overrides. Its returned paths may therefore be incomplete.

### 7.4 Logging

When supplied, `logger.debug()` records the resulting path list.
An empty list indicates no matches in the searched directories.

---

## 8. Implementation Considerations

### 8.1 Calendar Syntax Coverage

Only the implemented keyword, weekday, date, time, list, and range
rules are supported. Other syntax can be retained as text without
being understood or validated.

### 8.2 Overwritten Tokens

Multiple tokens in the same classification category silently replace
one another in `parse_oncalendar()`.

### 8.3 Range Expansion Cost

`expand_range()` has no numeric expansion bound. Large numeric intervals
can allocate large lists.

### 8.4 Runtime Parsing Assumptions

The metadata parser assumes a timer appears in `parts[0]`, which is
not the usual position in standard `systemctl list-timers` output.
Its positional slicing also does not account reliably for formatted
timestamps and duration columns.

### 8.5 Execution and Scope Consistency

Runtime metadata collection uses `local_command()` for system scope
when no sudo password is supplied. The Loader's `run_systemd()`
uses `sudo_run()` for system scope. These behaviors differ.

### 8.6 Drop-in Precedence

`find_dropins()` gathers files without implementing systemd's
complete search-path, override, and precedence rules.

### 8.7 Error Propagation

No comprehensive exception handling is implemented for command,
filesystem, or expansion errors.

### 8.8 Validation Boundary

A populated `CalendarSpec`, metadata dictionary, or drop-in path list
is not proof of a valid, complete, or executable systemd configuration.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Calendar keyword and weekday recognition
* Descriptive calendar component extraction
* Supported range and list expansion
* Human-readable calendar summaries
* Textual runtime metadata collection
* Read-only drop-in path discovery

### 9.2 Excluded Responsibilities

* Full systemd calendar grammar validation
* Cron conversion or compatibility evaluation
* Base unit-file parsing
* Drop-in content parsing and merging
* Model construction beyond `CalendarSpec`
* Configuration persistence
* Service lifecycle changes
* GUI presentation

### 9.3 Relationships

The Models module defines `WEEKDAYS` and `CalendarSpec`.
Discovery consumes `get_timer_runtime_metadata()`.
Loader consumes `find_dropins()`; Builder handles configuration
parsing and merging. Compatibility and conversion remain separate.

---

## 10. Architectural Invariants

### 10.1 Descriptive Parsing Boundary

Parsing shall not imply full systemd syntax validation.

### 10.2 No Implicit Cron Compatibility

Calendar parsing shall not establish cron compatibility.

### 10.3 Original Expression Preservation

`CalendarSpec.raw` shall retain the stripped original expression.

### 10.4 Structured Calendar Results

Calendar components shall be returned through `CalendarSpec`.

### 10.5 Complete Weekday Matching

Weekday recognition shall use a full expression match.

### 10.6 Weekday Ordering

Expanded weekday ranges shall follow `WEEKDAYS`, including wraparound.

### 10.7 Inclusive Numeric Ranges

Supported ascending numeric ranges shall include both endpoints.

### 10.8 Unsupported Range Preservation

Unsupported ranges shall not be silently converted into different semantics.

### 10.9 Duplicate Retention

Field expansion shall not silently remove repeated list elements.

### 10.10 Read-Only Metadata Retrieval

Runtime metadata collection shall not modify systemd units.

### 10.11 Timer-Keyed Results

Runtime metadata results shall be keyed by identified timer unit names.
The current extraction logic needs verification against systemctl output.

### 10.12 String Metadata Values

Runtime metadata values shall remain strings unless explicitly converted.

### 10.13 Read-Only Drop-in Discovery

Drop-in discovery shall not modify unit files.

### 10.14 Path Representation

Discovered drop-ins shall be represented as `Path` objects.

### 10.15 Delegated Merging

The Parsers module shall not merge or serialize drop-in contents.

### 10.16 Discovery and Loading Separation

Metadata and path discovery shall remain separate from full task loading.

### 10.17 Conservative Parsing

Unknown scheduling syntax shall not be assigned invented semantics.

### 10.18 Scope Consistency

Metadata and drop-in discovery should use the scope requested by the
caller. The current drop-in API does not enforce this invariant.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* Discovery.md
* Loader.md
* Builder.md
* CalendarConverter.md
* Compatibility.md

Additional related documents should be linked as they become available.

---