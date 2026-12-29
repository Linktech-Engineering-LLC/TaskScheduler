# Systemd Builder

**Title:** Systemd Builder  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd, PySide6  
**Source:** `TaskScheduler/systemd/builder.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Unit Parsing](#5-unit-parsing)
6. [Drop-in Configuration](#6-drop-in-configuration)
7. [Model Construction](#7-model-construction)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Systemd Builder module provides configuration processing and model
construction functionality for the TaskScheduler Systemd subsystem.

The module converts parsed systemd unit configurations into structured
application models representing services and timers.

It also provides supporting functionality for:

* Parsing native systemd unit files
* Processing systemd drop-in configurations
* Merging configuration sections
* Preserving configuration comments
* Constructing service and timer models
* Launching a schedule builder dialog

The module operates primarily on the structured representations defined
in `models.py`.

Its responsibilities currently span configuration parsing, merging,
model construction, and limited GUI integration.

---

## 2. Purpose

The Builder module provides a translation layer between native systemd
configuration and TaskScheduler application models.

Its primary objectives are:

* Convert unit-file configuration into structured models
* Combine base configuration with drop-in overrides
* Preserve unsupported configuration directives
* Retain available configuration comments
* Normalize selected configuration values
* Support downstream visualization and editing workflows

The module does not directly install, enable, disable, start, or stop
systemd units.

---

## 3. Architecture

The Builder module participates in the Systemd configuration processing
workflow.

### 3.1 Configuration Processing

The general processing sequence is:

```text
Systemd Unit Files
        |
        v
parse_systemd_unit()
        |
        v
ParsedUnitFile
        |
        +--------------------+
        |                    |
        v                    v
Base Configuration      Drop-in Files
        |                    |
        |                    v
        |              parse_dropins()
        |                    |
        +---------+----------+
                  |
                  v
          merge_unit_sections()
                  |
                  v
          ParsedUnitSection
                  |
          +-------+-------+
          |               |
          v               v
  build_service_unit()  build_timer_unit()
          |               |
          v               v
  SystemdServiceUnit   SystemdTimerUnit
```

The caller coordinates the processing sequence.

The Builder module supplies the individual operations but does not
implement a complete discovery-to-model orchestration workflow.

### 3.2 Model Dependencies

The module uses the following models and definitions:

* `ParsedUnitFile`
* `ParsedUnitSection`
* `SystemdServiceUnit`
* `SystemdTimerUnit`
* `MONOTONIC_KEYS`

Directive support information is obtained from:

* `SUPPORTED_DIRECTIVES`

This definition is imported from `directive_policy.py`.

### 3.3 GUI Dependency

The module also provides `ScheduleBuilderDialog`, which depends on:

* `QDialog`
* `QDialogButtonBox`
* `QVBoxLayout`
* `ScheduleEditorWidget`

`ScheduleEditorWidget` is imported from the shared TaskScheduler UI
package.

This introduces a GUI dependency into a module that otherwise performs
configuration processing.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `ScheduleBuilderDialog` | Provides a dialog for schedule editing |
| `build_timer_unit()` | Constructs a structured timer model |
| `build_service_unit()` | Constructs a structured service model |
| `merge_unit_sections()` | Merges base and drop-in configuration sections |
| `parse_systemd_unit()` | Parses a native systemd unit file |
| `parse_dropins()` | Parses multiple drop-in files |
| `merge_file_comments()` | Combines file-level comments |

### 4.2 ScheduleBuilderDialog

`ScheduleBuilderDialog` provides a modal schedule editing interface.

The dialog contains:

* A `ScheduleEditorWidget`
* An OK button
* A Cancel button

The dialog initializes with a title of `Schedule Builder` and a size
of 750 by 600 pixels.

#### Public Methods

```python
get_schedule()
set_schedule(schedule)
```

`get_schedule()` delegates schedule retrieval to the embedded editor.

`set_schedule()` delegates schedule initialization to the embedded editor.

The dialog does not directly construct a `SystemdTimerUnit`.

### 4.3 build_timer_unit()

```python
build_timer_unit(
    name: str,
    parsed: ParsedUnitFile,
    merged_timer: ParsedUnitSection,
) -> SystemdTimerUnit
```

Constructs a `SystemdTimerUnit` from parsed unit metadata and a merged
timer configuration section.

The function initializes the model using:

* Unit name
* Fragment path
* Unit description
* Calendar schedules
* Monotonic schedules
* Timer options
* Activated unit association
* Unsupported timer directives

The returned model represents the interpreted timer configuration.

### 4.4 build_service_unit()

```python
build_service_unit(
    name: str,
    parsed: ParsedUnitFile,
    merged_service: ParsedUnitSection,
) -> SystemdServiceUnit
```

Constructs a `SystemdServiceUnit` from parsed unit metadata and a merged
service configuration section.

The function populates supported service attributes and preserves
unsupported directives from the available `[Service]` and `[Unit]`
sections.

### 4.5 merge_unit_sections()

```python
merge_unit_sections(
    base: ParsedUnitSection,
    dropins: list[ParsedUnitFile],
) -> ParsedUnitSection
```

Combines a base configuration section with matching sections from
drop-in files.

The function creates a new `ParsedUnitSection` rather than modifying
the supplied base section directly.

### 4.6 parse_systemd_unit()

```python
parse_systemd_unit(path: Path) -> ParsedUnitFile
```

Reads a systemd unit file and converts its contents into a structured
`ParsedUnitFile`.

### 4.7 parse_dropins()

```python
parse_dropins(
    paths: list[Path],
    logger=None,
) -> list[ParsedUnitFile]
```

Processes a list of drop-in file paths.

Successfully parsed files are returned in input order.

Individual parsing failures are caught, allowing processing to continue
with subsequent files.

### 4.8 merge_file_comments()

```python
merge_file_comments(
    base: ParsedUnitFile,
    dropins: list[ParsedUnitFile],
) -> list[str]
```

Combines file-level comments from the base unit file and its drop-ins.

Comments from the base file appear first, followed by comments from
each drop-in in input order.

---

## 5. Unit Parsing

### 5.1 Parsing Model

The parser converts native systemd unit-file content into:

```text
ParsedUnitFile
├── path
├── sections
│   ├── Unit
│   ├── Service
│   └── Timer
└── file_comments
```

Each section is represented by a `ParsedUnitSection`.

A section contains:

* Section name
* Directive entries
* Comments preceding the section
* Comments associated with directives

The parser is not restricted to the three section names shown above.

### 5.2 Directive Representation

Directive values are stored as lists.

For example:

```ini
[Service]
ExecStartPre=/usr/bin/prepare
ExecStartPre=/usr/bin/check
ExecStart=/usr/bin/application
```

Produces entries equivalent to:

```python
{
    "ExecStartPre": [
        "/usr/bin/prepare",
        "/usr/bin/check",
    ],
    "ExecStart": [
        "/usr/bin/application",
    ],
}
```

This representation allows repeated directive keys to be retained.

Whether repeated values are valid depends on the directive's
configuration policy.

### 5.3 Comment Handling

The parser recognizes full-line comments beginning with `#`.

Comments preceding a section header are stored in:

```python
ParsedUnitSection.comments_before
```

Comments preceding a directive are associated with that directive
through:

```python
ParsedUnitSection.comments_inline
```

Other pending comments may be transferred into:

```python
ParsedUnitFile.file_comments
```

The current parser does not guarantee lossless preservation of all
comments or original file formatting.

In particular, trailing pending comments are not explicitly flushed
when parsing reaches the end of the file.

### 5.4 Parsing Limitations

The current implementation uses line-oriented parsing.

It does not explicitly implement:

* Systemd line continuation handling
* Full systemd quoting and escaping semantics
* Preservation of original whitespace
* Preservation of original directive ordering across different keys
* Lossless round-trip serialization

These limitations are relevant when using parsed configuration as the
basis for editing and persistence.

---

## 6. Drop-in Configuration

### 6.1 Purpose

Systemd drop-in files allow configuration to be supplemented or
overridden without directly modifying the original unit file.

The Builder module provides functions for parsing drop-ins and
combining their contents with a base configuration.

### 6.2 Drop-in Parsing

`parse_dropins()` accepts a list of file paths.

Each file is processed independently using `parse_systemd_unit()`.

If parsing fails:

1. The exception is caught.
2. An error is logged if a logger was supplied.
3. Processing continues with the remaining files.

The function returns only successfully parsed files.

### 6.3 Section Merging

`merge_unit_sections()` begins by copying the base section.

For each matching drop-in section:

* Existing directive values are replaced by the drop-in values.
* New directives are added.
* Section comments are appended.
* Directive-associated comments are extended.

The resulting section is returned as a new object.

### 6.4 Merge Precedence

Drop-ins are processed in the order supplied by the caller.

When multiple drop-ins define the same directive, the last processed
drop-in takes precedence.

The function does not independently discover, sort, or prioritize
drop-in files.

### 6.5 Merge Limitations

The current merge implementation applies replacement semantics to
every directive key.

This is a simplified merge policy and does not reproduce all native
systemd directive-specific behaviors.

Some systemd directives support multiple values, accumulation, or
explicit list-reset semantics.

Those behaviors must be considered before treating the merged result
as a complete representation of systemd's effective configuration.

---

## 7. Model Construction

### 7.1 Timer Models

`build_timer_unit()` creates a `SystemdTimerUnit`.

#### Calendar Scheduling

Calendar expressions are copied from:

```ini
OnCalendar=
```

Multiple values are retained in the model's `on_calendar` list.

#### Monotonic Scheduling

Monotonic directives are selected using:

```python
MONOTONIC_KEYS
```

For each recognized directive, the first available value is stored
in the model's `monotonic` mapping.

#### Timer Options

The following directives are mapped:

| Directive | Model Attribute |
|---|---|
| `AccuracySec` | `accuracy_sec` |
| `RandomizedDelaySec` | `randomized_delay_sec` |
| `RandomizedOffsetSec` | `randomized_offset_sec` |
| `Persistent` | `persistent` |
| `FixedRandomDelay` | `fixed_random_delay` |
| `OnClockChange` | `on_clock_change` |
| `OnTimezoneChange` | `on_timezone_change` |
| `WakeSystem` | `wake_system` |
| `RemainAfterElapse` | `remain_after_elapse` |
| `Unit` | `unit` |

Boolean conversion recognizes the following values as true:

```text
yes
true
1
on
```

Comparison is case-insensitive and surrounding whitespace is removed.

Other supplied values are interpreted as false.

Most optional Boolean fields default to `False` when absent.

`RemainAfterElapse` retains `None` when the directive is absent.

#### Unsupported Timer Directives

Directives not included in the function's local supported set are
copied into:

```python
unit.unsupported_directives
```

Keys are qualified with the section name.

Example:

```python
{
    "Timer.CustomDirective": ["value"]
}
```

### 7.2 Service Models

`build_service_unit()` creates a `SystemdServiceUnit`.

#### Execution Configuration

The function maps:

* `ExecStart`
* `ExecStartPre`
* `ExecStartPost`
* `WorkingDirectory`
* `Type`
* `Restart`
* `RestartSec`
* `TimeoutStartSec`
* `RuntimeMaxSec`

#### Execution Identity

The function maps:

* `User`
* `Group`

#### Resource Configuration

The function maps:

* `Nice`
* `CPUWeight`
* `IOWeight`
* `MemoryMax`

Numeric values for `Nice`, `CPUWeight`, and `IOWeight` are converted
using Python's `int()` function.

Invalid numeric values can therefore raise `ValueError`.

#### Output Configuration

The function maps:

* `StandardOutput`
* `StandardError`

#### Environment Configuration

Environment entries are processed from:

```ini
Environment=
```

Each entry containing an equals sign is split at the first equals
sign.

The resulting name and value are stored in:

```python
svc.environment
```

The current implementation performs basic string processing rather
than complete systemd environment assignment parsing.

Repeated environment names overwrite earlier values in the model's
dictionary.

#### Unsupported Service Directives

Unsupported directives are identified using:

```python
SUPPORTED_DIRECTIVES
```

The function examines the supplied merged `[Service]` section and
the `[Unit]` section from the parsed base file.

Unsupported entries are copied into:

```python
svc.unsupported_directives
```

Keys are qualified by section name.

Examples:

```text
Service.CustomDirective
Unit.CustomDirective
```

### 7.3 Configuration Preservation

Both model builders preserve selected unsupported directives.

This provides a mechanism for retaining configuration that is not
represented by dedicated model attributes.

However, unsupported-directive preservation is not equivalent to
lossless configuration preservation.

The builders do not themselves preserve every original formatting
detail, comment association, or section structure in the returned
service and timer models.

---

## 8. Architectural Boundaries

### 8.1 Responsibilities

The Builder module is responsible for:

* Parsing unit-file content
* Parsing drop-in files
* Merging configuration sections
* Combining file-level comments
* Constructing service models
* Constructing timer models
* Preserving selected unsupported directives
* Providing the schedule builder dialog

### 8.2 Excluded Responsibilities

The module does not directly perform:

* Systemd resource discovery
* Systemctl execution
* Unit installation
* Unit enablement or disablement
* Service lifecycle management
* Configuration persistence
* Main application orchestration

### 8.3 Separation of Concerns

The current implementation combines several responsibilities:

1. Configuration parsing
2. Configuration merging
3. Model construction
4. GUI dialog presentation

These responsibilities are individually identifiable and may be
separated into dedicated modules if future maintenance requires it.

Such separation should preserve existing public interfaces and
behavior unless an intentional architectural change is approved.

---

## 9. Architectural Invariants

The following invariants describe the intended architectural
constraints of the Builder module.

### 9.1 Structured Model Output

Service and timer construction shall produce the corresponding
strongly typed application models.

### 9.2 Input Preservation

Configuration processing should avoid modifying supplied parsed
configuration objects.

The current section-merging implementation copies its base data
before applying overrides.

### 9.3 Repeated Directive Support

Parsed directives shall retain multiple values where they occur.

Validation of whether repetition is permitted belongs to the
appropriate directive policy.

### 9.4 Unsupported Directive Preservation

Unsupported directives should remain available for subsequent
configuration processing.

They must not be silently discarded merely because the editor does
not expose dedicated controls for them.

### 9.5 Deterministic Merge Order

Drop-in merging shall respect the order supplied by the caller.

Given identical inputs and ordering, the merge operation should
produce equivalent results.

### 9.6 Configuration Integrity

Editing workflows must preserve configuration information that is
outside the scope of the requested modification.

The current parser and builder provide partial preservation support.

Complete round-trip preservation requires additional validation
before persistence functionality can rely on these representations.

### 9.7 Separation from Systemd Lifecycle Operations

Model construction shall remain independent of unit installation,
activation, and lifecycle management.

---

## 10. Documentation

### 10.1 Navigation

* [Systemd README](../README.md)
* [Systemd GUI README](../gui/README.md)
* TaskScheduler Schedule conversion
* Systemd architecture

These documents are maintained under the appropriate Systemd
documentation directories.

---