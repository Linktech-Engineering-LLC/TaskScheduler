# Systemd Cron Compatibility

**Title:** Systemd Cron Compatibility  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/compatibility.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Compatibility Rules](#5-compatibility-rules)
6. [Validation Workflow](#6-validation-workflow)
7. [Limitations](#7-limitations)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Systemd Cron Compatibility module evaluates whether a Systemd
scheduled task can be represented as a standard cron entry.

Compatibility evaluation considers both the timer schedule and
the associated service configuration.

The module uses the Calendar Converter to determine whether the
timer's calendar expression can be translated into a supported
five-field cron expression.

Additional validation ensures that service execution requirements
and timer behavior do not depend on Systemd functionality that
the current cron conversion process cannot preserve.

The module follows a conservative compatibility policy.

Tasks containing unsupported configuration are rejected rather
than partially converted.

---

## 2. Purpose

The Compatibility module provides a validation layer between
Systemd task models and cron scheduling.

Its primary responsibilities include:

* Evaluating Systemd task compatibility with cron
* Rejecting unsupported service directives
* Rejecting monotonic timer schedules
* Validating calendar schedule requirements
* Rejecting unsupported timer behavior
* Validating service execution configuration
* Delegating calendar conversion
* Providing explicit incompatibility reasons
* Returning compatible cron expressions

The module does not perform actual task conversion, installation,
or persistence.

It determines whether conversion is permitted under the currently
implemented compatibility rules.

---

## 3. Architecture

The Compatibility module operates on an existing `SystemdTask`
model.

It does not discover, load, or parse Systemd unit files.

### 3.1 Compatibility Workflow

```text
SystemdTask
     |
     v
Service Directive Validation
     |
     v
Timer Type Validation
     |
     v
Calendar Schedule Validation
     |
     v
Timer Behavior Validation
     |
     v
calendar_to_cron()
     |
     v
Service Execution Validation
     |
     v
CronCompatibility
```

Validation stops at the first incompatible condition.

The returned result contains either:

* A compatible cron expression
* An incompatibility reason

### 3.2 Dependencies

| Dependency | Purpose |
|---|---|
| `SystemdTask` | Complete Systemd task representation |
| `CronCompatibility` | Structured compatibility result |
| `calendar_to_cron()` | Strict calendar expression conversion |

The module does not depend on PySide6 or direct Systemd
operating system interfaces.

### 3.3 Design Principle

Compatibility must be established before attempting to convert
a Systemd task into a cron entry.

A valid calendar expression alone does not establish compatibility.

The associated service configuration must also be representable
within the supported cron execution model.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `check_cron_compatibility()` | Evaluates complete task compatibility |
| `UNSUPPORTED_SERVICE_DIRECTIVES` | Identifies service-related directives considered incompatible |

### 4.2 check_cron_compatibility()

```python
check_cron_compatibility(
    task: SystemdTask,
) -> CronCompatibility
```

Evaluates a Systemd task against the supported cron conversion rules.

The function examines:

* Service directives
* Timer schedule type
* Calendar expressions
* Randomized execution delays
* Timer persistence
* Service execution commands
* Service type
* Execution identity
* Working directory
* Environment configuration

The function returns a `CronCompatibility` model.

### 4.3 CronCompatibility

The result model represents the outcome of compatibility evaluation.

A successful result is constructed as:

```python
CronCompatibility(
    compatible=True,
    cron_expression=expression,
)
```

An incompatible result is constructed with:

```python
CronCompatibility(
    False,
    "Reason for incompatibility",
)
```

The exact model field definitions are maintained in `models.py`.

### 4.4 UNSUPPORTED_SERVICE_DIRECTIVES

The module defines the following unsupported directives:

```python
UNSUPPORTED_SERVICE_DIRECTIVES = {
    "ExecStartPre",
    "ExecStartPost",
    "ExecCondition",
    "ExecStop",
    "ExecStopPost",
    "Restart",
    "Requires",
    "Wants",
    "After",
    "Before",
    "ConditionPathExists",
    "AssertPathExists",
    "RootDirectory",
    "RootImage",
    "PrivateNetwork",
}
```

These directives represent execution, dependency, condition,
isolation, or lifecycle behavior that the current cron conversion
process does not support.

The list is not intended to represent every possible Systemd
directive.

---

## 5. Compatibility Rules

### 5.1 Unsupported Service Directives

The first validation checks:

```python
task.service.unsupported_directives
```

If this mapping contains any entries, the task is rejected.

The first available directive key is included in the returned
incompatibility reason.

This is a blanket rejection policy.

The current implementation does not distinguish between unsupported
directives that might be harmless and those that fundamentally
prevent conversion.

### 5.2 Monotonic Scheduling

Tasks using monotonic timer scheduling are rejected.

Examples of monotonic timer directives include:

* `OnBootSec`
* `OnStartupSec`
* `OnActiveSec`
* `OnUnitActiveSec`
* `OnUnitInactiveSec`

Cron schedules are calendar-based and cannot directly preserve
Systemd monotonic scheduling behavior.

### 5.3 Calendar Schedule Requirements

The timer must contain exactly one `OnCalendar` expression.

The following conditions are rejected:

* No calendar expression
* Multiple calendar expressions

This restriction ensures that the converter processes one
unambiguous calendar schedule.

### 5.4 Randomized Execution Delays

The following randomized delay values are accepted:

```python
None
""
"0"
"0s"
```

Other values are rejected.

The current implementation uses exact string comparisons.

Equivalent zero-duration representations are not necessarily
recognized.

### 5.5 Persistent Timers

Persistent timer behavior is rejected.

Systemd persistent timers can trigger missed executions after
a system becomes available again.

Standard cron does not provide equivalent behavior.

Consequently:

```python
schedule.persistent
```

Must evaluate to false.

### 5.6 Calendar Expression Compatibility

The timer's calendar expression is passed to:

```python
calendar_to_cron()
```

If conversion returns `None`, the task is rejected.

This delegates calendar syntax and scheduling compatibility
validation to the Calendar Converter.

### 5.7 Execution Command Requirements

The service must contain exactly one `ExecStart` command.

The following configurations are rejected:

* No `ExecStart` command
* Multiple `ExecStart` commands

The compatibility checker does not independently validate the
command's contents.

### 5.8 Service Type

The following service types are accepted:

```python
None
"oneshot"
```

Other service types are rejected.

The checker does not attempt to translate service lifecycle
semantics into cron.

### 5.9 Execution Identity

Services specifying either of the following are rejected:

```ini
User=
Group=
```

The current conversion process does not support translating
Systemd execution identity configuration into cron.

### 5.10 Working Directory

Services specifying:

```ini
WorkingDirectory=
```

Are rejected.

The converter does not attempt to reproduce working directory
configuration through shell commands or cron environment settings.

### 5.11 Environment Configuration

Services containing environment entries are rejected.

The checker examines:

```python
service.environment
```

A nonempty mapping causes incompatibility.

Environment conversion is not currently supported.

---

## 6. Validation Workflow

### 6.1 Validation Order

The function evaluates compatibility in the following order:

| Order | Validation |
|---|---|
| 1 | Unsupported service directives |
| 2 | Monotonic timer scheduling |
| 3 | Calendar schedule presence |
| 4 | Single calendar expression |
| 5 | Randomized execution delay |
| 6 | Persistent timer behavior |
| 7 | Calendar-to-cron conversion |
| 8 | Single execution command |
| 9 | Service type |
| 10 | User and group configuration |
| 11 | Working directory |
| 12 | Environment configuration |
| 13 | Additional unsupported directive check |

Validation terminates immediately when a condition fails.

### 6.2 Successful Evaluation

When every validation succeeds, the function returns:

```python
CronCompatibility(
    compatible=True,
    cron_expression=expression,
)
```

The resulting cron expression originates from `calendar_to_cron()`.

### 6.3 Failed Evaluation

When a validation fails, the function returns a result containing:

* `compatible=False`
* An explanatory incompatibility reason

For example:

```text
Monotonic timers are not cron-compatible.
```

The function does not collect every incompatibility in a single
evaluation.

Only the first detected failure is reported.

### 6.4 Deterministic Evaluation

Compatibility evaluation does not depend on the current time,
system clock, or operating system scheduling state.

For equivalent task models, the compatibility result is intended
to remain consistent.

---

## 7. Limitations

### 7.1 Unsupported Directive Handling

The checker rejects any entry in:

```python
service.unsupported_directives
```

This provides a conservative safeguard.

However, it also means that compatibility depends on which
directives the model builder classifies as unsupported.

### 7.2 Directive Key Representation

The Builder module stores unsupported directives using
section-qualified keys.

For example:

```text
Service.CustomDirective
Unit.CustomDirective
```

The compatibility checker performs an additional lookup using
unqualified directive names:

```python
task.service.unsupported_directives.get(directive)
```

These representations are not directly equivalent.

Furthermore, the earlier blanket rejection makes this additional
lookup unreachable for any nonempty unsupported-directive mapping.

The additional validation is therefore redundant under the
current implementation.

### 7.3 Incomplete Timer Option Validation

The checker explicitly evaluates:

* Monotonic scheduling
* Randomized delay
* Persistence

Other timer options are not individually evaluated.

Examples include:

* `AccuracySec`
* `RandomizedOffsetSec`
* `FixedRandomDelay`
* `OnClockChange`
* `OnTimezoneChange`
* `WakeSystem`
* `RemainAfterElapse`

Some of these options can affect execution behavior.

Consequently, successful compatibility evaluation does not
guarantee complete equivalence between Systemd and cron.

### 7.4 Service Configuration Coverage

The checker validates selected service properties.

It does not independently inspect every modeled service attribute.

For example, resource-management and output configuration may
require additional compatibility rules.

### 7.5 Model Completeness

Compatibility evaluation depends on the completeness and
accuracy of the supplied `SystemdTask`.

Configuration omitted during parsing or model construction
cannot be evaluated by this function.

### 7.6 No Conversion Execution

The module does not create a `CronEntry`.

It returns a compatibility result and a cron expression when
the supported checks succeed.

Task conversion and installation remain separate responsibilities.

---

## 8. Architectural Boundaries

### 8.1 Responsibilities

The Compatibility module is responsible for:

* Evaluating Systemd-to-cron compatibility
* Enforcing supported conversion constraints
* Identifying incompatible timer behavior
* Identifying incompatible service configuration
* Delegating calendar conversion
* Returning structured compatibility results

### 8.2 Excluded Responsibilities

The module does not perform:

* Systemd unit discovery
* Unit-file parsing
* Model construction
* Cron entry creation
* Cron installation
* Systemd installation
* Task persistence
* GUI presentation
* Scheduler lifecycle operations

### 8.3 Relationship to Other Components

The module consumes structured Systemd models and delegates
calendar translation to the Calendar Converter.

It does not modify the supplied task.

Compatibility evaluation is intended to remain separate from
conversion execution.

---

## 9. Architectural Invariants

### 9.1 Conservative Compatibility

Tasks containing known unsupported functionality shall be
rejected rather than partially converted.

### 9.2 Explicit Failure

Incompatible tasks shall return a structured result identifying
the reason for rejection.

### 9.3 Single Calendar Schedule

Only tasks containing exactly one supported calendar expression
shall be accepted.

### 9.4 No Monotonic Conversion

Monotonic timer behavior shall not be represented as ordinary
calendar-based cron scheduling.

### 9.5 No Persistent Timer Conversion

Persistent timer behavior shall not be silently discarded during
compatibility evaluation.

### 9.6 Service Execution Constraints

Accepted tasks shall contain exactly one execution command and
use a supported service type.

### 9.7 No Unsupported Execution Context

Services requiring unsupported execution identity, working
directory, or environment behavior shall be rejected.

### 9.8 Deterministic Results

Equivalent input models shall produce equivalent compatibility
results.

### 9.9 No Side Effects

Compatibility evaluation shall not modify Systemd configuration,
cron configuration, or application models.

### 9.10 Compatibility Before Conversion

Compatibility validation shall precede any operation that
attempts to convert a Systemd task into a cron entry.

A successful result indicates acceptance under the implemented
rules, not a universal guarantee of execution equivalence.

---

## 10. Documentation

### 10.1 Navigation

* [Systemd Overview](../README.md)
* [TaskScheduler Overview](../../README.md)

### 10.2 Related Documents

* [Calendar Converter](CalendarConverter.md)
* [Builder](Builder.md)
* Models
* Parsers
* Schedule Converter
* Systemd Architecture

Additional links should be established as the corresponding
documentation files are created.

---