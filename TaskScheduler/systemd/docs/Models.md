# Systemd Models

**Title:** Systemd Models  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** Python 3.10+, systemd integration components  
**Source:** `TaskScheduler/systemd/models.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Configuration Models](#5-configuration-models)
6. [Task and Schedule Models](#6-task-and-schedule-models)
7. [Schedule Descriptor Construction](#7-schedule-descriptor-construction)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Models module defines the structured data
representations used by TaskScheduler to describe systemd
configuration, scheduling, runtime metadata, and task identity.

The module provides dataclasses for:

* Parsed systemd configuration sections
* Parsed systemd unit files
* Service unit configuration
* Timer unit configuration
* Calendar schedule components
* Unified scheduling metadata
* Complete systemd tasks
* Cron compatibility results

It also provides a function for constructing unified schedule
descriptors from parsed timer configuration and systemd runtime
properties.

The module does not directly communicate with systemd.

Its primary responsibility is representing configuration and
runtime information in consistent Python data structures.

---

## 2. Purpose

The Systemd Models module establishes a common data model
for TaskScheduler's systemd integration.

Its primary responsibilities include:

* Defining structured representations of parsed unit files
* Representing service configuration and execution parameters
* Representing timer scheduling directives
* Preserving unsupported configuration directives
* Representing calendar and monotonic scheduling information
* Associating runtime metadata with scheduling configuration
* Preserving configuration comments and source references
* Combining timer and service models into complete tasks
* Providing convenient task properties for consuming components
* Representing cron compatibility evaluation results

The module separates configuration representation from parsing,
validation, persistence, and systemd lifecycle operations.

---

## 3. Architecture

The module defines the data structures shared by the systemd
integration components.

### 3.1 Model Relationships

```text
              ParsedUnitFile
                    |
                    v
             ParsedUnitSection
                    |
          +---------+---------+
          |                   |
          v                   v
   SystemdTimerUnit    SystemdServiceUnit
          |                   |
          |                   |
          v                   |
 SystemdScheduleDescriptor    |
          |                   |
          +---------+---------+
                    |
                    v
                SystemdTask
                    |
          +---------+---------+
          |                   |
          v                   v
    Task Properties     Consuming Components
```

The diagram illustrates the logical relationship between
configuration models.

The actual parsing and construction workflows are implemented
by supporting modules.

### 3.2 Dependencies

| Dependency | Purpose |
|---|---|
| `dataclass` | Defines structured data models |
| `field` | Provides independent mutable defaults |
| `Path` | Represents filesystem paths |

The module does not directly depend on:

* PySide6
* PythonTools
* systemctl
* External command execution
* Configuration file I/O

### 3.3 Design Principle

The module separates three categories of information:

1. Configuration values obtained from systemd unit files.
2. Runtime properties obtained from the systemd service manager.
3. Derived information presented to TaskScheduler components.

These categories are associated through structured models
without requiring the models themselves to perform system
operations.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `WEEKDAYS` | Defines abbreviated weekday names |
| `MONOTONIC_KEYS` | Identifies monotonic scheduling directives |
| `CronCompatibility` | Represents cron compatibility results |
| `ParsedUnitSection` | Represents a parsed configuration section |
| `ParsedUnitFile` | Represents a parsed systemd unit file |
| `SystemdServiceUnit` | Represents service configuration |
| `SystemdTimerUnit` | Represents timer configuration |
| `CalendarSpec` | Represents calendar schedule components |
| `SystemdScheduleDescriptor` | Represents unified scheduling metadata |
| `SystemdTask` | Associates timer, service, and schedule models |
| `build_schedule_descriptor()` | Constructs scheduling descriptors |

### 4.2 WEEKDAYS

```python
WEEKDAYS = [
    "Mon",
    "Tue",
    "Wed",
    "Thu",
    "Fri",
    "Sat",
    "Sun",
]
```

Defines abbreviated weekday names in Monday-through-Sunday order.

The list is mutable.

The module does not independently validate weekday expressions
against this list.

### 4.3 MONOTONIC_KEYS

```python
MONOTONIC_KEYS = {
    "OnBootSec",
    "OnStartupSec",
    "OnUnitActiveSec",
    "OnUnitInactiveSec",
    "OnActiveSec",
    "OnFailureSec",
}
```

Defines the directive names recognized by the schedule
descriptor builder as monotonic scheduling entries.

The collection is a mutable set.

Iteration order is not guaranteed.

The module does not validate whether every listed directive
is supported by the installed systemd version.

### 4.4 CronCompatibility

```python
@dataclass(frozen=True)
class CronCompatibility:
    compatible: bool
    reason: str = ""
    cron_expression: str | None = None
```

Represents the result of a cron compatibility evaluation.

| Field | Type | Purpose |
|---|---|---|
| `compatible` | `bool` | Indicates compatibility |
| `reason` | `str` | Explanation of the result |
| `cron_expression` | `str \| None` | Optional equivalent cron expression |

The dataclass is frozen.

Its fields cannot be reassigned through normal attribute
assignment after construction.

The model does not perform compatibility evaluation itself.

---

## 5. Configuration Models

### 5.1 ParsedUnitSection

```python
@dataclass
class ParsedUnitSection:
    name: str
    entries: dict[str, list[str]]
    comments_before: list[str]
    comments_inline: dict[str, list[str]]
```

Represents a parsed systemd configuration section.

| Field | Purpose |
|---|---|
| `name` | Section name |
| `entries` | Directive names and their values |
| `comments_before` | Comments preceding the section |
| `comments_inline` | Comments associated with directives |

Directive values are stored as lists.

For example:

```python
entries = {
    "ExecStart": [
        "/usr/bin/example --first",
        "/usr/bin/example --second",
    ],
}
```

This representation permits multiple values to be associated
with the same directive name.

The model does not determine whether repeated values are valid
for a particular directive.

### 5.2 ParsedUnitFile

```python
@dataclass
class ParsedUnitFile:
    path: Path
    sections: dict[str, ParsedUnitSection]
    file_comments: list[str]
```

Represents a parsed systemd unit file.

| Field | Purpose |
|---|---|
| `path` | Source file location |
| `sections` | Parsed configuration sections |
| `file_comments` | File-level comments |

The model preserves the parsed structure but does not
independently read or write configuration files.

### 5.3 SystemdServiceUnit

```python
@dataclass(slots=True)
class SystemdServiceUnit:
    name: str
    fragment_path: Path
```

The complete dataclass contains service identity,
execution configuration, unit dependencies, resource controls,
output handling, and unsupported directives.

#### Identity and Execution

| Field | Type | Default |
|---|---|---|
| `name` | `str` | Required |
| `fragment_path` | `Path` | Required |
| `description` | `str \| None` | `None` |
| `exec_start` | `list[str]` | Empty list |
| `working_directory` | `Path \| None` | `None` |
| `environment` | `dict[str, str]` | Empty dictionary |
| `type` | `str \| None` | `None` |
| `user` | `str \| None` | `None` |
| `group` | `str \| None` | `None` |

#### Unit Configuration

| Field | Type | Default |
|---|---|---|
| `documentation` | `list[str]` | Empty list |
| `requires` | `list[str]` | Empty list |
| `wants` | `list[str]` | Empty list |
| `after` | `list[str]` | Empty list |
| `before` | `list[str]` | Empty list |
| `conflicts` | `list[str]` | Empty list |

These fields support multiple values for dependency and
ordering directives.

The model does not independently validate duplicate values.

#### Resource Management

| Field | Type | Default |
|---|---|---|
| `nice` | `int \| None` | `None` |
| `cpu_weight` | `int \| None` | `None` |
| `io_weight` | `int \| None` | `None` |
| `memory_max` | `str \| None` | `None` |

The model stores resource configuration values without
performing range or semantic validation.

#### Service Execution Options

| Field | Type | Default |
|---|---|---|
| `restart` | `str \| None` | `None` |
| `restart_sec` | `str \| None` | `None` |
| `timeout_start_sec` | `str \| None` | `None` |
| `runtime_max_sec` | `str \| None` | `None` |

#### Output Handling

| Field | Type | Default |
|---|---|---|
| `standard_output` | `str \| None` | `None` |
| `standard_error` | `str \| None` | `None` |

#### Additional Execution Commands

| Field | Type | Default |
|---|---|---|
| `exec_start_pre` | `list[str]` | Empty list |
| `exec_start_post` | `list[str]` | Empty list |

These fields permit multiple execution commands.

#### Unsupported Directives

```python
unsupported_directives: dict[str, list[str]]
```

Stores additional service directives not represented by
the dedicated model fields.

The dictionary preserves directive names and associated values.

The model does not determine whether these directives are
valid systemd configuration or cron-compatible.

### 5.4 SystemdTimerUnit

```python
@dataclass(slots=True)
class SystemdTimerUnit:
    name: str
    fragment_path: Path
```

Represents a systemd timer configuration.

#### Identity

| Field | Type | Default |
|---|---|---|
| `name` | `str` | Required |
| `fragment_path` | `Path` | Required |
| `description` | `str \| None` | `None` |

#### Calendar Scheduling

```python
on_calendar: list[str]
```

Stores calendar scheduling expressions.

Multiple expressions are supported.

The model does not independently parse or validate them.

#### Monotonic Scheduling

```python
monotonic: dict[str, str]
```

Stores monotonic scheduling directives and their values.

The model does not independently validate duration expressions.

#### Timer Options

| Field | Type | Default |
|---|---|---|
| `accuracy_sec` | `str \| None` | `None` |
| `randomized_delay_sec` | `str \| None` | `None` |
| `randomized_offset_sec` | `str \| None` | `None` |
| `persistent` | `bool` | `False` |
| `fixed_random_delay` | `bool` | `False` |
| `on_clock_change` | `bool` | `False` |
| `on_timezone_change` | `bool` | `False` |
| `wake_system` | `bool` | `False` |
| `remain_after_elapse` | `bool \| None` | `None` |

The distinction between `False` and `None` is preserved
where defined by the model.

#### Activated Unit

```python
unit: str | None = None
```

Identifies the unit activated by the timer.

When absent, the Loader may derive the associated service name
from the timer name.

#### Runtime Information

| Field | Type | Default |
|---|---|---|
| `next_run` | `str \| None` | `None` |
| `last_run` | `str \| None` | `None` |

These fields store runtime scheduling information.

They are not populated by the dataclass constructor unless
values are explicitly supplied.

#### Unsupported Directives

```python
unsupported_directives: dict[str, list[str]]
```

Preserves timer directives not represented by dedicated fields.

The model does not independently validate their semantics.

### 5.5 CalendarSpec

```python
@dataclass(slots=True)
class CalendarSpec:
    raw: str
    years: list[str]
    months: list[str]
    days: list[str]
    weekdays: list[str]
    times: list[str]
```

Represents a calendar expression separated into components.

| Field | Purpose |
|---|---|
| `raw` | Original calendar expression |
| `years` | Year components |
| `months` | Month components |
| `days` | Day-of-month components |
| `weekdays` | Weekday components |
| `times` | Time components |

The model does not independently parse calendar expressions.

Parsing and validation are responsibilities of supporting
calendar-processing components.

---

## 6. Task and Schedule Models

### 6.1 SystemdScheduleDescriptor

```python
@dataclass
class SystemdScheduleDescriptor:
    calendar: list[str]
    calendar_comments: list[str]
    monotonic: dict[str, str]
    monotonic_comments: list[str]
    accuracy_sec: str | None
    randomized_delay_sec: str | None
    persistent: bool
    unit_state: str
    load_state: str
    fragment_path: Path
    dropins: list[Path]
    source_path: Path | None
    generated_by: str | None
    comments: list[str]
    timer_section_comments: list[str]
    schedule_comments: dict[str, list[str]]
```

Represents scheduling configuration, runtime properties,
and source metadata associated with a systemd timer.

### 6.2 Scheduling Fields

| Field | Purpose |
|---|---|
| `calendar` | Calendar expressions |
| `calendar_comments` | Comments associated with calendar directives |
| `monotonic` | Monotonic scheduling directives |
| `monotonic_comments` | Comments associated with monotonic directives |
| `accuracy_sec` | Timer accuracy setting |
| `randomized_delay_sec` | Randomized scheduling delay |
| `persistent` | Persistent timer setting |

### 6.3 Runtime State Fields

| Field | Purpose |
|---|---|
| `unit_state` | Value obtained from `UnitFileState` |
| `load_state` | Value obtained from `LoadState` |

These fields preserve the property values supplied by
the systemd command output.

They are not normalized by the descriptor model.

### 6.4 Source Metadata

| Field | Purpose |
|---|---|
| `fragment_path` | Base unit file path |
| `dropins` | Associated drop-in file paths |
| `source_path` | Optional systemd source path |
| `generated_by` | Optional generator information |

### 6.5 Comment Preservation

| Field | Purpose |
|---|---|
| `comments` | File-level comments |
| `timer_section_comments` | Comments preceding the timer section |
| `schedule_comments` | Directive-associated comments |

These fields allow configuration metadata to remain available
to subsequent processing components.

The descriptor does not independently serialize comments.

### 6.6 SystemdTask

```python
@dataclass(slots=True)
class SystemdTask:
    timer: SystemdTimerUnit
    service: SystemdServiceUnit
    schedule: SystemdScheduleDescriptor
```

Represents a complete TaskScheduler systemd task.

The model associates:

1. Timer configuration.
2. Service configuration.
3. Unified scheduling metadata.

### 6.7 Derived Task Properties

The `SystemdTask` model exposes several read-only properties.

| Property | Source | Result |
|---|---|---|
| `name` | `timer.name` | Timer unit name |
| `calendar` | `timer.on_calendar` | Calendar expressions |
| `command` | `service.exec_start` | Execution commands |
| `enabled` | `schedule.unit_state` | Boolean |
| `active` | `schedule.load_state` | Boolean |
| `schedule_string` | `timer.on_calendar` | Comma-separated string |
| `status` | Derived state | Status string |

These properties provide convenient access to information
stored in the associated models.

### 6.8 Enabled Property

```python
@property
def enabled(self) -> bool:
    return self.schedule.unit_state == "enabled"
```

Returns `True` only when `unit_state` exactly equals:

```text
enabled
```

Other systemd unit-file states return `False`.

### 6.9 Active Property

```python
@property
def active(self) -> bool:
    return self.schedule.load_state == "active"
```

Returns `True` only when `load_state` exactly equals:

```text
active
```

### 6.10 Schedule String

```python
@property
def schedule_string(self) -> str:
    return ", ".join(self.timer.on_calendar)
```

Combines calendar expressions into a comma-separated string.

An empty calendar list produces an empty string.

### 6.11 Status Property

The status property derives a simplified state from the
`enabled` and `active` properties.

| Enabled | Active | Status |
|---|---|---|
| `True` | `True` | `enabled` |
| `True` | `False` | `inactive` |
| `False` | `True` | `disabled` |
| `False` | `False` | `disabled` |

The status property does not expose every possible systemd
unit state.

It provides a simplified TaskScheduler representation.

---

## 7. Schedule Descriptor Construction

### 7.1 Function Signature

```python
def build_schedule_descriptor(
    merged_timer: ParsedUnitSection,
    show_output: dict[str, str],
    file_comments: list[str],
    dropins: list[Path],
    fragment_path: Path,
) -> SystemdScheduleDescriptor
```

Constructs a unified scheduling descriptor from parsed timer
configuration and systemd runtime properties.

### 7.2 Calendar Extraction

Calendar expressions are obtained using:

```python
calendar = merged_timer.entries.get(
    "OnCalendar",
    [],
)
```

Associated comments are obtained using:

```python
calendar_comments = merged_timer.comments_inline.get(
    "OnCalendar",
    [],
)
```

Multiple calendar expressions are preserved in the returned list.

### 7.3 Monotonic Extraction

Monotonic scheduling directives are identified using
`MONOTONIC_KEYS`.

```python
monotonic = {
    k: merged_timer.entries[k][0]
    for k in MONOTONIC_KEYS
    if k in merged_timer.entries
}
```

Only the first value associated with each recognized
monotonic directive is retained.

Additional values are not represented in the descriptor's
monotonic mapping.

### 7.4 Monotonic Comments

Comments associated with monotonic directives are collected
using:

```python
monotonic_comments = [
    c
    for k in MONOTONIC_KEYS
    for c in merged_timer.comments_inline.get(k, [])
]
```

The resulting list combines comments from all recognized
monotonic directive names.

Because `MONOTONIC_KEYS` is a set, the ordering of comments
across different directive names is not guaranteed.

### 7.5 Timer Option Extraction

The builder extracts:

```python
accuracy_sec = merged_timer.entries.get(
    "AccuracySec",
    [None],
)[0]
```

```python
randomized_delay_sec = merged_timer.entries.get(
    "RandomizedDelaySec",
    [None],
)[0]
```

```python
persistent = (
    merged_timer.entries.get(
        "Persistent",
        ["false"],
    )[0].lower() == "true"
)
```

Only the first configured value is examined for these
directives.

The `Persistent` value is converted to a boolean using
a case-insensitive comparison with `"true"`.

### 7.6 Runtime Property Mapping

Runtime properties are obtained from `show_output`.

| Systemd Property | Descriptor Field |
|---|---|
| `UnitFileState` | `unit_state` |
| `LoadState` | `load_state` |
| `SourcePath` | `source_path` |
| `GeneratedBy` | `generated_by` |

Missing state properties default to empty strings.

A missing or empty `SourcePath` produces `None`.

### 7.7 Source Path Conversion

When a nonempty `SourcePath` is available, it is converted
to a `Path` object.

```python
Path(show_output["SourcePath"])
```

Otherwise:

```python
None
```

### 7.8 Descriptor Construction

The function returns a `SystemdScheduleDescriptor`
containing:

* Calendar expressions and comments
* Monotonic scheduling directives and comments
* Selected timer options
* Systemd state properties
* Fragment and source paths
* Drop-in references
* File-level comments
* Timer section comments
* Directive-associated comments

The function does not modify systemd configuration files.

---

## 8. Implementation Considerations

### 8.1 Mutable Defaults

Mutable dataclass fields use `field(default_factory=...)`
where defaults are defined.

This prevents independently constructed instances from
sharing default list or dictionary objects.

### 8.2 Dataclass Mutability

The models use different dataclass configurations.

| Model | Frozen | Slots |
|---|---|---|
| `CronCompatibility` | Yes | No |
| `ParsedUnitSection` | No | No |
| `ParsedUnitFile` | No | No |
| `SystemdServiceUnit` | No | Yes |
| `SystemdTimerUnit` | No | Yes |
| `CalendarSpec` | No | Yes |
| `SystemdScheduleDescriptor` | No | No |
| `SystemdTask` | No | Yes |

The slotted models restrict ordinary creation of undeclared
instance attributes.

They are not immutable.

### 8.3 Type Annotations

Type annotations describe expected field types.

The dataclasses do not independently enforce these types
at runtime.

Callers and validation components remain responsible for
ensuring appropriate values.

### 8.4 Repeated Directive Values

Several fields preserve multiple values using lists.

Examples include:

* `exec_start`
* `exec_start_pre`
* `exec_start_post`
* `on_calendar`
* `requires`
* `wants`
* `after`
* `before`
* `conflicts`

The models do not independently reject duplicate values.

Duplicate validation belongs to the appropriate configuration
validation component.

### 8.5 Unsupported Directive Preservation

Service and timer models contain:

```python
unsupported_directives: dict[str, list[str]]
```

These fields provide storage for additional configuration
directives.

The models do not determine whether such directives are
valid, supported, or compatible with cron.

### 8.6 Descriptor Value Selection

The schedule descriptor builder selects the first value
for recognized monotonic directives and selected timer options.

This differs from fields such as `OnCalendar`, where the
complete value list is retained.

Callers should not assume that every repeated directive
is preserved in the same form.

### 8.7 Empty Directive Value Lists

The descriptor builder directly accesses index zero
for several directive values.

For example:

```python
merged_timer.entries[k][0]
```

If a recognized directive exists with an empty value list,
an `IndexError` may occur.

The builder does not independently validate list contents.

### 8.8 Runtime State Interpretation

The `SystemdTask` properties compare state strings using
exact equality.

For example:

```python
self.schedule.unit_state == "enabled"
```

Other valid systemd states are not interpreted as enabled.

The simplified `status` property should not be treated
as a complete representation of systemd runtime state.

### 8.9 Runtime State Property Selection

The `active` property uses:

```python
schedule.load_state
```

The schedule descriptor builder populates this field from
the systemd `LoadState` property.

Systemd's `LoadState` describes whether a unit definition
is loaded, while `ActiveState` describes runtime activation.

Consequently, the current implementation does not reliably
represent actual runtime activity through the `active`
property.

This distinction should be reviewed separately from the
documentation update.

### 8.10 Source Metadata

The schedule descriptor preserves fragment paths,
drop-in references, and optional source metadata.

These fields provide information needed by subsequent
configuration processing.

The module does not independently verify that every
referenced path exists.

### 8.11 Calendar Parsing

`CalendarSpec` provides storage for parsed calendar components.

The module does not implement calendar expression parsing
or conversion.

These responsibilities belong to the relevant calendar
processing components.

### 8.12 Cron Compatibility

`CronCompatibility` represents compatibility results.

The model does not perform compatibility evaluation.

Compatibility decisions are made by supporting components.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

The Systemd Models module is responsible for:

* Defining structured configuration models
* Representing parsed unit sections and files
* Representing service and timer configuration
* Preserving additional directive values
* Representing runtime scheduling metadata
* Associating timer and service configurations
* Providing derived task properties
* Constructing unified schedule descriptors
* Representing cron compatibility results

### 9.2 Excluded Responsibilities

The module does not perform:

* Systemd command execution
* Unit-file discovery
* Configuration file parsing
* Drop-in discovery
* Configuration persistence
* Systemd lifecycle operations
* Directive value validation
* Duplicate value validation
* Cron expression conversion
* Cron compatibility evaluation
* GUI presentation

### 9.3 Relationship to Other Components

The Builder module constructs service and timer models
from parsed configuration.

The Loader module coordinates unit loading and task
construction.

The Discovery module retrieves existing systemd tasks.

The Compatibility module evaluates whether systemd
configuration can be represented by cron.

GUI components may consume these models when displaying
or editing task configuration.

The models themselves remain independent of the GUI.

---

## 10. Architectural Invariants

### 10.1 Structured Configuration Representation

Systemd configuration shall be represented through
explicitly defined data models.

### 10.2 Separation of Configuration and Runtime State

Configuration values and runtime metadata shall remain
distinguishable within the model architecture.

### 10.3 Multiple Directive Values

Directives supporting multiple values shall retain
list-based representations where defined by the model.

### 10.4 Independent Mutable Defaults

Mutable default collections shall be created independently
for each model instance.

### 10.5 Unsupported Directive Preservation

Service and timer models shall provide storage for
unsupported configuration directives.

### 10.6 Model Independence

Data models shall not directly execute systemd commands
or modify system configuration files.

### 10.7 Explicit Task Composition

A `SystemdTask` shall associate a timer, service,
and schedule descriptor.

### 10.8 Derived Property Consistency

Derived task properties shall obtain their values from
the associated models.

### 10.9 Configuration Metadata Availability

Available comments, source paths, and drop-in references
shall remain accessible through the appropriate models.

### 10.10 Delegated Validation

The models shall not independently determine directive
validity or cron compatibility.

### 10.11 Calendar Expression Preservation

Calendar expressions shall remain available in their
original string representation.

### 10.12 Monotonic Directive Classification

The schedule descriptor builder shall use the defined
monotonic directive collection when extracting monotonic
scheduling information.

### 10.13 Explicit Runtime State Mapping

Runtime state properties shall be mapped explicitly
from systemd metadata.

### 10.14 No Implicit Systemd Operations

Constructing or accessing model instances shall not
automatically execute systemd commands.

### 10.15 Configuration Fidelity

Model structures should preserve information required
for subsequent configuration editing and serialization.

### 10.16 Separation of Compatibility Results

Cron compatibility results shall remain distinct from
systemd configuration and task models.

### 10.17 Deterministic Derived Status

Given identical stored state values, the derived
`SystemdTask.status` property shall return the same result.

### 10.18 No Automatic Configuration Validation

Successful model construction shall not imply that
the represented systemd configuration is valid,
installable, or executable.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Builder.md
* Discovery.md
* Loader.md
* Parsers.md
* Compatibility.md
* CalendarConverter.md

Additional related documentation should be linked as the
corresponding modules are documented.

---