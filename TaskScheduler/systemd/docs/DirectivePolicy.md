# Systemd Directive Policy

**Title:** Systemd Directive Policy  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/directive_policy.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Directive Classification](#5-directive-classification)
6. [Validation Workflow](#6-validation-workflow)
7. [Implementation Considerations](#7-implementation-considerations)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Systemd Directive Policy module defines which systemd
configuration directives are recognized by TaskScheduler's
systemd-to-cron conversion infrastructure.

The module provides a centralized directive classification policy
and functions for identifying configuration directives that fall
outside that policy.

Directive recognition does not imply cron compatibility.

A recognized directive may still contain values or behaviors
that cannot be represented by standard cron scheduling.

The module performs structural directive classification rather
than complete configuration validation.

---

## 2. Purpose

The Directive Policy module establishes a consistent mechanism
for identifying supported and unsupported systemd directives.

Its primary responsibilities include:

* Maintaining recognized directives by systemd section
* Identifying directives outside the recognized policy
* Rejecting directives in unknown sections
* Providing deterministic unsupported-directive reports
* Supporting configuration processing and compatibility evaluation
* Separating directive recognition from semantic compatibility

The module does not convert systemd configuration into cron.

It provides classification information used by other components
in the conversion workflow.

---

## 3. Architecture

The Directive Policy module operates on parsed systemd
configuration structures.

### 3.1 Classification Workflow

```text
ParsedUnitFile
      |
      v
check_unit_directives()
      |
      v
Section Entry Mapping
      |
      v
find_unsupported_directives()
      |
      v
SUPPORTED_DIRECTIVES
      |
      v
Unsupported Directive List
```

The module can also operate directly on a mapping of sections
and directives without requiring a `ParsedUnitFile`.

### 3.2 Dependencies

| Dependency | Purpose |
|---|---|
| `Mapping` | Abstract mapping interface |
| `Sequence` | Abstract directive value sequence |
| `ParsedUnitFile` | Parsed systemd configuration model |

The module does not require PySide6 or direct interaction
with the systemd service manager.

### 3.3 Design Principle

Directive classification and cron compatibility are separate
operations.

The directive policy answers:

> Is this directive recognized by the conversion infrastructure?

Compatibility evaluation answers:

> Can this configuration be represented without losing required
> scheduling or execution behavior?

A recognized directive must not automatically be considered
cron-compatible.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `SUPPORTED_DIRECTIVES` | Defines recognized directives by section |
| `find_unsupported_directives()` | Identifies directives outside the supplied policy |
| `check_unit_directives()` | Applies the policy to a parsed unit file |

### 4.2 SUPPORTED_DIRECTIVES

```python
SUPPORTED_DIRECTIVES: dict[str, frozenset[str]]
```

Defines recognized directive names grouped by systemd
configuration section.

Each section contains an immutable set of directive names.

The outer dictionary remains mutable.

The policy currently recognizes directives in:

* `[Unit]`
* `[Service]`
* `[Timer]`
* `[Install]`

### 4.3 find_unsupported_directives()

```python
find_unsupported_directives(
    sections: Mapping[str, Mapping[str, Sequence[str]]],
    allowed: Mapping[str, frozenset[str]] = SUPPORTED_DIRECTIVES,
) -> list[str]
```

Examines a mapping of systemd sections and their directives.

The function:

1. Iterates through each supplied section.
2. Retrieves the permitted directive set for that section.
3. Examines each directive name.
4. Records directives absent from the permitted set.
5. Returns a sorted list of unsupported directives.

Unsupported directives are formatted as:

```text
[Section] Directive
```

For example:

```text
[Service] ExecCondition
```

The function does not inspect directive values.

### 4.4 check_unit_directives()

```python
check_unit_directives(
    parsed: ParsedUnitFile,
    allowed: Mapping[str, frozenset[str]] = SUPPORTED_DIRECTIVES,
) -> list[str]
```

Provides a convenience interface for validating a
`ParsedUnitFile`.

The function extracts section entries from the parsed model
and delegates classification to:

```python
find_unsupported_directives()
```

The returned result is a sorted list of unsupported
directive identifiers.

---

## 5. Directive Classification

### 5.1 Unit Directives

The `[Unit]` section recognizes:

| Directive | Purpose |
|---|---|
| `Description` | Human-readable unit description |
| `Documentation` | References to unit documentation |

Other `[Unit]` directives are classified as unsupported.

### 5.2 Service Directives

The `[Service]` section recognizes the following directives.

#### Core Configuration

* `Type`
* `ExecStart`
* `User`
* `Group`
* `WorkingDirectory`
* `Environment`

#### Service Execution Options

* `Restart`
* `RestartSec`
* `TimeoutStartSec`
* `RuntimeMaxSec`

#### Output Handling

* `StandardOutput`
* `StandardError`

#### Resource Management

* `Nice`
* `CPUWeight`
* `IOWeight`
* `MemoryMax`

Recognition does not imply that these settings can be
reproduced in cron.

For example, `User`, `Group`, and `WorkingDirectory`
are recognized by the policy but rejected by the current
compatibility checker when configured.

### 5.3 Timer Directives

The `[Timer]` section recognizes the following directives.

#### Calendar Scheduling

* `OnCalendar`

#### Monotonic Scheduling

* `OnBootSec`
* `OnStartupSec`
* `OnActiveSec`
* `OnUnitActiveSec`
* `OnUnitInactiveSec`

#### Timer Options

* `AccuracySec`
* `RandomizedDelaySec`
* `RandomizedOffsetSec`
* `Persistent`
* `FixedRandomDelay`
* `OnClockChange`
* `OnTimezoneChange`
* `WakeSystem`
* `RemainAfterElapse`

#### Activated Unit

* `Unit`

Monotonic scheduling directives are recognized but are not
considered cron-compatible by the current compatibility checker.

### 5.4 Install Directives

The `[Install]` section currently recognizes:

```ini
WantedBy=
```

Other installation directives are classified as unsupported.

### 5.5 Unknown Sections

Sections absent from `SUPPORTED_DIRECTIVES` receive an
empty permitted directive set.

Consequently, every directive within an unknown section
is classified as unsupported.

An unknown section containing no directives does not
produce an unsupported entry.

### 5.6 Directive Name Matching

Directive names are compared using exact string membership.

The module does not:

* Normalize directive capitalization
* Correct misspelled directive names
* Apply aliases
* Interpret directive values
* Validate repeated directive values

These responsibilities are outside the current classification
implementation.

---

## 6. Validation Workflow

### 6.1 Direct Mapping Validation

The classification function can operate directly on a
section mapping.

Example:

```python
sections = {
    "Unit": {
        "Description": ["Example service"],
    },
    "Service": {
        "Type": ["oneshot"],
        "ExecStart": ["/usr/bin/example"],
        "ExecCondition": ["/usr/bin/check"],
    },
}
```

Calling:

```python
find_unsupported_directives(sections)
```

Returns:

```python
[
    "[Service] ExecCondition",
]
```

### 6.2 Parsed Unit Validation

A parsed unit can be checked using:

```python
unsupported = check_unit_directives(parsed)
```

The function examines the directive names stored in each
parsed section.

The caller receives a list of unsupported directive identifiers.

### 6.3 Custom Policies

Both validation functions accept an optional `allowed`
mapping.

This permits callers to provide a different directive
classification policy without modifying the default
`SUPPORTED_DIRECTIVES` mapping.

Example:

```python
custom_policy = {
    "Service": frozenset({
        "Type",
        "ExecStart",
    }),
}
```

Calling:

```python
find_unsupported_directives(
    sections,
    allowed=custom_policy,
)
```

Applies the custom policy instead of the default policy.

Sections omitted from the custom mapping are treated
as having no permitted directives.

### 6.4 Result Ordering

Unsupported directives are returned using:

```python
sorted(unsupported)
```

This ensures deterministic alphabetical ordering
independent of the original section traversal order.

### 6.5 Empty Results

An empty result:

```python
[]
```

Indicates that no directive names fall outside the
supplied policy.

It does not establish:

* Valid directive values
* Valid systemd configuration
* Cron compatibility
* Successful configuration parsing
* Safe configuration persistence

---

## 7. Implementation Considerations

### 7.1 Recognition Versus Compatibility

The most important distinction is that
`SUPPORTED_DIRECTIVES` defines recognized directives,
not universally compatible directives.

For example:

```ini
[Service]
Restart=always
```

The directive is recognized by the policy.

However, cron does not provide equivalent native
service restart management.

The compatibility checker must evaluate such behavior
separately.

### 7.2 Directive Value Validation

The module examines directive names only.

It does not validate:

* Numeric ranges
* Boolean values
* Time durations
* File paths
* Execution commands
* Environment assignments
* Directive-specific enumeration values

Value validation belongs to the appropriate configuration
validation or compatibility component.

### 7.3 Repeated Directives

The policy does not determine whether a directive may
appear multiple times.

For example:

```ini
[Service]
ExecStartPre=/usr/bin/prepare
ExecStartPre=/usr/bin/check
```

`ExecStartPre` is not currently included in the default
recognized service directive set.

Regardless of recognition status, this module does not
evaluate duplicate or repeated values.

Repeated-directive validation must be handled separately.

### 7.4 Builder Integration

The Builder module imports:

```python
SUPPORTED_DIRECTIVES
```

It uses this policy when identifying unsupported
directives in service and unit configuration sections.

The Builder stores unsupported directives using
section-qualified identifiers such as:

```text
Service.ExecCondition
Unit.Requires
```

This differs from the display format returned by
`find_unsupported_directives()`:

```text
[Service] ExecCondition
[Unit] Requires
```

Consumers should not assume these formats are interchangeable.

### 7.5 Compatibility Integration

The Compatibility module evaluates unsupported directives
stored in the `SystemdServiceUnit` model.

A nonempty unsupported-directive mapping causes the
current compatibility checker to reject the task.

Consequently, changes to the recognized directive policy
can affect compatibility evaluation indirectly.

Adding a directive to `SUPPORTED_DIRECTIVES` may prevent
the Builder from classifying it as unsupported.

That does not mean the directive's behavior has become
cron-compatible.

Any policy expansion should therefore be accompanied by
a review of the compatibility rules.

### 7.6 Timer Policy Consistency

The Builder currently uses a locally defined directive set
when preserving unsupported timer directives.

The Directive Policy module separately defines recognized
`[Timer]` directives.

These definitions should remain synchronized to avoid
inconsistent classification.

### 7.7 Policy Scope

The current policy is intentionally limited.

It is not a complete catalog of all directives supported
by systemd.

Unknown directives may be valid systemd configuration
while remaining unsupported by TaskScheduler's conversion
infrastructure.

---

## 8. Architectural Boundaries

### 8.1 Responsibilities

The Directive Policy module is responsible for:

* Maintaining recognized directive sets
* Classifying directive names
* Identifying unknown directives
* Identifying directives in unknown sections
* Supporting custom classification policies
* Producing deterministic classification results

### 8.2 Excluded Responsibilities

The module does not perform:

* Unit-file parsing
* Directive value validation
* Duplicate value validation
* Model construction
* Calendar conversion
* Cron compatibility evaluation
* Configuration persistence
* Systemd lifecycle operations
* GUI presentation

### 8.3 Relationship to Other Components

The module provides classification information consumed
by other Systemd components.

It does not determine whether a complete Systemd task
can be converted into cron.

That responsibility belongs to the Compatibility module.

---

## 9. Architectural Invariants

### 9.1 Recognition Is Not Compatibility

A directive being recognized by the policy shall not
automatically establish cron compatibility.

### 9.2 Section-Specific Classification

Directive recognition shall be evaluated within the
context of its containing systemd section.

### 9.3 Unknown Directive Rejection

Directives absent from the permitted set for their
section shall be reported as unsupported.

### 9.4 Unknown Section Handling

ation Modification

Classification shall not modify the supplied configuration
mapping or parsed unit model.

### 9.7 Policy Independence

Callers may supply alternate classification policies
without modifying the default policy.

### 9.8 Separation of Validation Responsibilities

Directive recognition, directive value validation,
and cron compatibility shall remain distinct concerns.

### 9.9 Conservative Policy Expansion

Adding recognized directives must not implicitly
authorize unsupported cron conversion behavior.

### 9.10 Preservation of Unsupported Configuration

Unsupported directives should remain available to
configuration processing components rather than being
silently discarded.

The Directive Policy module identifies unsupported
directives but does not itself preserve or serialize them.

---

## 10. Documentation

### 10.1 Navigation

* ../README.md
* ../../README.md

### 10.2 Related Documents

* [Builder](Builder.md)
* CalendarConverter.md
* Compatibility.md

Additional related documentation should be linked as
the corresponding modules are documented.

---