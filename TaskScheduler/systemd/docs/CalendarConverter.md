# Systemd Calendar Converter

**Title:** Systemd Calendar Converter  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/calendar_converter.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Supported Conversions](#5-supported-conversions)
6. [Conversion Rules](#6-conversion-rules)
7. [Validation and Limitations](#7-validation-and-limitations)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Systemd Calendar Converter provides strict conversion of supported
systemd `OnCalendar` expressions into standard five-field cron expressions.

The module is designed to prevent conversions that would knowingly
alter scheduling semantics.

Unlike descriptive schedule parsers, the converter validates the
original systemd expression directly before attempting translation.

When an expression cannot be represented safely within the supported
conversion rules, the converter returns `None`.

The module does not modify the original systemd configuration.

---

## 2. Purpose

The Calendar Converter provides a controlled translation mechanism
between systemd calendar scheduling and cron scheduling.

Its primary responsibilities include:

* Recognizing supported systemd calendar keywords
* Parsing supported calendar expressions
* Converting weekday expressions
* Validating numeric date and time fields
* Rejecting unsupported scheduling constructs
* Preventing known semantic differences between systemd and cron
* Producing standard five-field cron expressions

The converter is intentionally conservative.

Unsupported expressions are rejected rather than approximated.

---

## 3. Architecture

The Calendar Converter operates independently of systemd unit
discovery, loading, and configuration persistence.

### 3.1 Conversion Workflow

```text
Systemd OnCalendar Expression
              |
              v
       Input Normalization
              |
              v
       Keyword Recognition
              |
              v
      Expression Parsing
              |
              v
       Field Validation
              |
              v
      Weekday Conversion
              |
              v
    Semantic Compatibility
              |
       +------+------+
       |             |
       v             v
   Supported     Unsupported
       |             |
       v             v
 Cron Expression    None
```

Keyword expressions are converted directly using a predefined
mapping.

Other expressions undergo structural and numeric validation.

### 3.2 Dependencies

The module uses:

| Dependency | Purpose |
|---|---|
| `re` | Regular expression validation |
| `models.WEEKDAYS` | Canonical weekday ordering |
| `parsers.is_weekday_expression()` | Recognition of supported weekday syntax |

The module does not require PySide6 or direct interaction with
the systemd service manager.

### 3.3 Output Representation

Successful conversions return a five-field cron expression:

```text
minute hour day-of-month month day-of-week
```

For example:

```text
30 8 * * 1
```

Represents execution at 08:30 every Monday under standard cron
field interpretation.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `calendar_to_cron()` | Public conversion interface |
| `_numeric_field()` | Numeric field validation |
| `_weekdays_to_cron()` | Weekday expression conversion |
| `WEEKDAY_NUMBERS` | Systemd weekday to cron weekday mapping |
| `KEYWORD_CRON` | Supported keyword conversions |
| `DATE_PATTERN` | Supported date syntax |
| `TIME_PATTERN` | Supported time syntax |

### 4.2 calendar_to_cron()

```python
calendar_to_cron(
    expression: str,
) -> str | None
```

Converts a supported systemd calendar expression into a standard
five-field cron expression.

Returns:

* `str`: Successfully converted cron expression
* `None`: Unsupported or invalid expression

The function does not raise an exception for ordinary unsupported
calendar syntax.

The supplied argument is expected to be a string.

### 4.3 _numeric_field()

```python
_numeric_field(
    value: str,
    minimum: int,
    maximum: int,
) -> str | None
```

Validates a numeric field against an inclusive range.

The function:

1. Accepts `*` as a wildcard.
2. Rejects nonnumeric values.
3. Converts numeric text to an integer.
4. Validates the integer against the permitted range.
5. Returns a normalized string representation.

Invalid values return `None`.

### 4.4 _weekdays_to_cron()

```python
_weekdays_to_cron(
    expression: str,
) -> str | None
```

Converts supported systemd weekday expressions into cron weekday
fields.

The function supports weekday selections recognized by
`is_weekday_expression()`.

Supported processing includes:

* Individual weekdays
* Comma-separated weekday selections
* Inclusive weekday ranges
* Elimination of duplicate weekdays

Weekday ranges are expanded using the canonical `WEEKDAYS` ordering.

Reverse ranges are rejected rather than interpreted as wrapping
around the end of the week.

If all seven weekdays are selected, the result is normalized to `*`.

### 4.5 WEEKDAY_NUMBERS

The weekday mapping is generated from `models.WEEKDAYS`.

Assuming the conventional Monday-through-Sunday ordering:

| Weekday | Cron Value |
|---|---|
| Mon | 1 |
| Tue | 2 |
| Wed | 3 |
| Thu | 4 |
| Fri | 5 |
| Sat | 6 |
| Sun | 0 |

The mapping uses modulo seven to represent Sunday as zero.

### 4.6 KEYWORD_CRON

The module provides direct conversion for recognized systemd
calendar keywords.

| Systemd Keyword | Cron Expression |
|---|---|
| `minutely` | `* * * * *` |
| `hourly` | `0 * * * *` |
| `daily` | `0 0 * * *` |
| `weekly` | `0 0 * * 1` |
| `monthly` | `0 0 1 * *` |
| `yearly` | `0 0 1 1 *` |
| `annually` | `0 0 1 1 *` |

Keyword matching is case-sensitive.

Leading and trailing whitespace is removed before matching.

---

## 5. Supported Conversions

### 5.1 Calendar Keywords

The following expression:

```text
daily
```

Produces:

```cron
0 0 * * *
```

The following expression:

```text
weekly
```

Produces:

```cron
0 0 * * 1
```

### 5.2 Time-Only Expressions

A time-only expression:

```text
08:30
```

Produces:

```cron
30 8 * * *
```

A time-only expression is interpreted as a recurring daily schedule.

### 5.3 Date and Time Expressions

The following expression:

```text
*-*-15 09:30:00
```

Produces:

```cron
30 9 15 * *
```

This represents execution on the fifteenth day of each month
at 09:30.

### 5.4 Weekday Expressions

The following expression:

```text
Mon..Fri 08:30
```

Produces:

```cron
30 8 * * 1,2,3,4,5
```

The weekday range is expanded into individual cron weekday values.

### 5.5 Combined Weekday and Time

The following expression:

```text
Mon,Wed,Fri 14:15
```

Produces:

```cron
15 14 * * 1,3,5
```

The converter retains the selected weekdays.

### 5.6 Wildcard Scheduling

The following expression:

```text
*-*-* 12:00
```

Produces:

```cron
0 12 * * *
```

Wildcard date fields are retained in the resulting cron expression.

---

## 6. Conversion Rules

### 6.1 Input Normalization

The converter removes leading and trailing whitespace:

```python
raw = expression.strip()
```

Internal whitespace is processed using Python string splitting.

The converter does not perform general calendar expression
normalization.

### 6.2 Expression Structure

Non-keyword expressions may contain:

* An optional weekday expression
* An optional date expression
* An optional time expression

The converter accepts a maximum of three whitespace-separated
components.

Default values are:

```text
Weekday: *
Date:    *-*-*
Time:    00:00:00
```

### 6.3 Date Validation

The supported date structure is:

```text
year-month-day
```

The year field must be `*`.

Month values must be:

```text
1 through 12
```

Day values must be:

```text
1 through 31
```

Month and day fields may also use `*`.

The converter validates field ranges but does not independently
validate every possible calendar date.

### 6.4 Time Validation

The supported time structure is:

```text
hour:minute[:second]
```

Hour values must be:

```text
0 through 23
```

Minute values must be:

```text
0 through 59
```

Seconds are optional.

When seconds are supplied, their numeric value must be zero.

The converter does not explicitly validate seconds against the
normal 0-through-59 range.

### 6.5 Seconds Compatibility

Standard five-field cron expressions do not contain a seconds field.

Consequently, the converter rejects nonzero seconds.

For example:

```text
08:30:15
```

Returns:

```python
None
```

The expression:

```text
08:30:00
```

Produces:

```cron
30 8 * * *
```

### 6.6 Year Compatibility

Standard five-field cron does not provide a year field.

Consequently, expressions containing a specific year are rejected.

For example:

```text
2026-12-25 08:00
```

Returns:

```python
None
```

### 6.7 Day-of-Month and Weekday Compatibility

Systemd calendar expressions combine weekday and day-of-month
constraints.

Standard cron commonly applies OR semantics when both fields
are restricted.

This difference can produce additional executions after conversion.

The converter therefore rejects expressions that restrict both
day-of-month and weekday.

For example:

```text
Mon *-*-15 08:00
```

Returns:

```python
None
```

This prevents a known scheduling semantic mismatch.

---

## 7. Validation and Limitations

### 7.1 Strict Conversion Policy

The converter follows a conservative conversion policy.

A conversion is accepted only when the expression passes the
implemented syntax, range, and compatibility checks.

Unsupported expressions return `None`.

The converter does not attempt approximate translations.

### 7.2 Unsupported Features

The current implementation does not support:

* Specific calendar years
* Nonzero seconds
* Calendar timezone specifications
* Complex date expressions
* Numeric ranges in date and time fields
* Step expressions
* Multiple calendar expressions supplied as one input
* Weekday ranges requiring wraparound interpretation
* Combined restricted weekday and day-of-month fields

### 7.3 Additional Limitations

The implementation does not account for every possible difference
between systemd calendar scheduling and cron execution.

In particular:

* Systemd timer accuracy and randomization settings are not converted.
* Timer persistence behavior is not represented.
* Cron and systemd may operate under different timezone configurations.
* Systemd timer activation behavior is outside the conversion scope.
* Calendar date validity is not fully checked.
* Seconds values are checked for zero but not fully range-validated.
* Wildcard hour or minute fields may introduce semantic differences
  depending on the original systemd expression.

Therefore, a successful conversion indicates compatibility with
the module's implemented rules, not a complete proof of behavioral
equivalence under every execution environment.

### 7.4 Failure Behavior

The converter returns `None` when an expression cannot be converted.

Callers should treat this as an unsupported conversion.

They should not silently substitute a different cron schedule.

The original systemd expression should remain available for
presentation or further processing.

---

## 8. Architectural Boundaries

### 8.1 Responsibilities

The Calendar Converter is responsible for:

* Calendar expression validation
* Supported keyword conversion
* Weekday translation
* Numeric field validation
* Cron expression construction
* Rejection of unsupported conversions

### 8.2 Excluded Responsibilities

The module does not perform:

* Systemd timer discovery
* Unit-file parsing
* Service configuration processing
* Timer installation
* Cron installation
* Schedule persistence
* Systemctl execution
* GUI presentation
* Timer lifecycle management

### 8.3 Relationship to Other Components

The converter depends on shared weekday definitions and parser
functionality.

It does not depend on the descriptive `CalendarSpec` representation.

This separation allows the converter to apply its own strict
validation rules rather than relying on a parser intended primarily
for schedule interpretation or display.

---

## 9. Architectural Invariants

### 9.1 No Approximate Conversion

Unsupported scheduling semantics shall not be knowingly replaced
with approximate cron expressions.

### 9.2 Explicit Failure

Unsupported expressions shall return `None`.

Callers must distinguish unsupported conversion from a valid
cron expression.

### 9.3 Five-Field Output

Successful conversions shall produce standard five-field cron
expressions.

### 9.4 No Year Translation

Expressions requiring a specific calendar year shall not be
translated into standard five-field cron.

### 9.5 No Nonzero Seconds

Expressions requiring nonzero seconds shall not be converted.

### 9.6 Weekday and Day-of-Month Compatibility

Expressions restricting both weekday and day-of-month shall be
rejected to avoid known cron scheduling differences.

### 9.7 Deterministic Conversion

Identical input expressions shall produce identical results.

Conversion shall not depend on the current date, system clock,
or runtime scheduling state.

### 9.8 No Configuration Modification

Conversion shall not modify the original systemd expression
or associated configuration.

### 9.9 Semantic Preservation

Successful conversions are intended to preserve scheduling
semantics within the supported feature set.

Full equivalence depends on additional execution-environment
conditions that are outside this module's current validation scope.

---

## 10. Documentation

### 10.1 Navigation

* [Systemd README](../README.md)
* [TaskScheduler README](../../README.md)

### 10.2 Related Documents

* [Builder](Builder.md)
* Models
* Parsers
* Schedule Converter
* Systemd Architecture
* Systemd Timer Configuration

Related document links should be updated as the corresponding
documentation files are created.

---