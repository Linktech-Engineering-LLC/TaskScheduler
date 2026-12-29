# Systemd Discovery

**Title:** Systemd Discovery  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/discovery.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Timer Enumeration](#5-timer-enumeration)
6. [Task Discovery Workflow](#6-task-discovery-workflow)
7. [Implementation Considerations](#7-implementation-considerations)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Systemd Discovery module provides timer enumeration and task
discovery functionality for TaskScheduler.

It identifies systemd timer units within a selected execution scope,
loads their configurations, associates available runtime scheduling
metadata, and constructs corresponding `SystemdTask` objects.

The module supports both user-level and system-level discovery.

Discovery operates on existing systemd configuration and runtime
information.

It does not create, modify, install, enable, disable, start, or stop
systemd units.

---

## 2. Purpose

The Discovery module establishes a centralized mechanism for
identifying systemd timers and representing them as TaskScheduler
task objects.

Its primary responsibilities include:

* Enumerating systemd timer units
* Supporting user-level and system-level discovery
* Retrieving runtime scheduling metadata
* Loading discovered timer configurations
* Associating runtime metadata with timer objects
* Delegating task construction to the Loader module
* Excluding timers that cannot be loaded or resolved
* Returning discovered tasks through a consistent interface

The module separates discovery orchestration from systemd command
execution, unit parsing, and task model construction.

These responsibilities are delegated to supporting Systemd modules.

---

## 3. Architecture

The Discovery module coordinates several existing Systemd components.

It acts as an orchestration layer rather than implementing command
execution or unit parsing directly.

### 3.1 Discovery Workflow

```text
discover_systemd_tasks()
          |
          v
get_timer_runtime_metadata()
          |
          v
list_systemd_timers()
          |
          v
run_systemd()
          |
          v
Timer Unit Names
          |
          v
load_timer_unit()
          |
          v
Attach Runtime Metadata
          |
          v
load_systemd_task()
          |
          v
list[SystemdTask]
```

Timer processing occurs sequentially.

Each discovered timer is loaded and evaluated independently.

A timer that cannot be loaded or resolved is excluded from the
returned task collection.

### 3.2 Dependencies

| Dependency | Purpose |
|---|---|
| `run_systemd()` | Executes systemd commands |
| `load_timer_unit()` | Loads timer unit configurations |
| `load_systemd_task()` | Constructs systemd task objects |
| `get_timer_runtime_metadata()` | Retrieves timer runtime information |
| `SystemdTask` | Represents a discovered task |

The module imports these components from:

* `.loader`
* `.models`
* `.parsers`

The module does not require PySide6.

### 3.3 Design Principle

Discovery identifies existing systemd tasks without changing their
configuration or execution state.

The module answers:

> Which systemd timers are available in the selected scope, and which
> can be represented as TaskScheduler task objects?

It does not answer:

> Are these tasks valid, editable, installable, or compatible with cron?

Those responsibilities belong to other TaskScheduler components.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `list_systemd_timers()` | Enumerates timer unit names |
| `discover_systemd_tasks()` | Coordinates timer loading and task construction |

### 4.2 list_systemd_timers()

```python
def list_systemd_timers(
    user: bool = True,
    sudo_password: str | None = None,
    logger=None,
) -> list[str]
```

Enumerates systemd timer units within the requested scope.

The function:

1. Constructs the appropriate `systemctl` command.
2. Executes the command through `run_systemd()`.
3. Processes the returned command output.
4. Identifies fields ending in `.timer`.
5. Collects discovered timer names.
6. Records the results when a logger is available.
7. Returns the timer name collection.

The function returns:

```python
list[str]
```

The returned names include the `.timer` suffix.

### 4.3 discover_systemd_tasks()

```python
def discover_systemd_tasks(
    user: bool = True,
    sudo_password: str | None = None,
    logger=None,
) -> list[SystemdTask]
```

Discovers timer units and constructs corresponding TaskScheduler
task objects.

The function:

1. Initializes an empty task collection.
2. Retrieves timer runtime metadata.
3. Enumerates available timer units.
4. Loads each timer configuration.
5. Attaches runtime metadata when available.
6. Delegates task construction to `load_systemd_task()`.
7. Collects successfully constructed tasks.
8. Returns the completed task collection.

The function returns:

```python
list[SystemdTask]
```

Timers that cannot be loaded or converted into task objects are
excluded from the result.

---

## 5. Timer Enumeration

### 5.1 User-Level Discovery

User-level discovery is the default behavior.

Calling:

```python
list_systemd_timers()
```

Constructs:

```bash
systemctl --user list-timers --all --no-pager --plain
```

The command queries the current user's systemd instance.

### 5.2 System-Level Discovery

System-level discovery is requested using:

```python
list_systemd_timers(user=False)
```

This constructs:

```bash
systemctl list-timers --all --no-pager --plain
```

The command queries the system-level systemd instance.

Privilege handling is delegated to `run_systemd()`.

### 5.3 Command Options

| Option | Purpose |
|---|---|
| `--user` | Selects the current user's systemd manager |
| `--all` | Includes inactive timers |
| `--no-pager` | Disables interactive pagination |
| `--plain` | Uses simplified output formatting |

The command does not request a specific output format such as JSON.

Timer names are extracted from the textual command output.

### 5.4 Timer Name Extraction

The function processes command output line by line.

Each line is divided into whitespace-separated fields.

The first field ending in:

```text
.timer
```

is added to the result list.

For example, a field containing:

```text
backup.timer
```

is recognized as a timer unit name.

Fields that do not end in `.timer` are ignored.

### 5.5 Enumeration Ordering

Timer names are appended in the order encountered in the command
output.

The module does not explicitly sort the results.

The module also does not perform duplicate elimination.

Consequently, ordering and uniqueness depend on the command output
received from `run_systemd()`.

### 5.6 Empty Results

An empty result:

```python
[]
```

may indicate:

* No timers were returned by systemctl
* The command produced no usable output
* No output fields matched the `.timer` suffix

The function does not distinguish these conditions.

---

## 6. Task Discovery Workflow

### 6.1 Runtime Metadata Collection

Task discovery begins by retrieving runtime scheduling information.

```python
runtime = get_timer_runtime_metadata(
    user,
    sudo_password,
    logger,
)
```

This operation occurs before timer enumeration.

The returned metadata is subsequently matched to discovered timer
names.

### 6.2 Timer Enumeration

The function obtains timer names using:

```python
list_systemd_timers(
    user,
    sudo_password,
    logger,
)
```

Each returned timer name is processed sequentially.

### 6.3 Timer Configuration Loading

Each timer is loaded through:

```python
timer = load_timer_unit(
    timer_name,
    user,
    sudo_password,
    logger,
)
```

If the loader returns a false value, processing continues with
the next timer.

The failed timer is not included in the task collection.

### 6.4 Runtime Metadata Association

When runtime metadata exists for a discovered timer, the module
assigns:

```python
timer.next_run = runtime[timer_name]["next"]
timer.last_run = runtime[timer_name]["last"]
```

The metadata keys are:

| Key | Destination |
|---|---|
| `next` | `timer.next_run` |
| `last` | `timer.last_run` |

The assignment occurs only when the timer name exists in the
runtime metadata mapping.

If no matching entry exists, the timer object's existing values
remain unchanged.

### 6.5 Task Construction

The loaded timer is passed to:

```python
task = load_systemd_task(
    timer,
    user,
    sudo_password,
    logger,
)
```

Task construction is delegated to the Loader module.

The Discovery module does not directly construct the associated
service configuration.

### 6.6 Result Collection

Successfully constructed tasks are appended to the result list.

```python
if task:
    tasks.append(task)
```

False values are excluded.

After all discovered timers have been processed, the function
returns the collected tasks.

### 6.7 Discovery Example

```python
tasks = discover_systemd_tasks(
    user=True,
    logger=logger,
)
```

This requests discovery from the current user's systemd instance.

The result contains successfully loaded `SystemdTask` objects.

The function does not modify the discovered systemd units.

---

## 7. Implementation Considerations

### 7.1 Scope Selection

Both public functions accept:

```python
user: bool = True
```

The default scope is the current user's systemd instance.

Setting `user=False` selects the system-level instance.

The module does not combine results from multiple scopes.

### 7.2 Privilege Handling

Both functions accept:

```python
sudo_password: str | None = None
```

This value is forwarded to supporting execution and loading
functions.

The Discovery module does not directly authenticate users or
execute privilege escalation commands.

### 7.3 Command Execution Results

The enumeration function receives:

```python
out, code, err = run_systemd(...)
```

Only `out` is processed directly.

The function does not explicitly inspect the returned exit code
or standard error.

Command execution failures may therefore produce incomplete or
empty discovery results, depending on the behavior of `run_systemd()`.

### 7.4 Runtime Metadata Availability

Runtime metadata is optional during task construction.

A timer without a matching runtime metadata entry can still be
loaded and converted into a task.

The module does not require `next_run` or `last_run` to be available.

### 7.5 Runtime Metadata Structure

The current implementation expects matching runtime metadata
entries to contain:

```python
"next"
"last"
```

These keys are accessed directly.

If a matching metadata entry lacks either key, a `KeyError` may
propagate to the caller.

The Discovery module does not validate the metadata structure
before assignment.

### 7.6 Loader Failures

Timer loading and task construction are delegated to the Loader.

False return values are handled by skipping the affected timer
or task.

Exceptions raised by the Loader are not caught within the
Discovery module.

### 7.7 Logging

The enumeration function records discovered timer names when
a logger is supplied.

```python
logger.debug(
    f"list_systemd_timers timers={timers}"
)
```

The task discovery function forwards the logger to supporting
operations.

It does not independently log the final task collection.

### 7.8 Text-Based Output Parsing

Timer enumeration depends on textual output from `systemctl`.

The parser identifies timer names using the `.timer` suffix.

This avoids reliance on fixed column positions but still depends
on the output containing recognizable timer unit names.

Changes in systemctl output formatting may affect discovery.

### 7.9 Sequential Processing

The module processes discovered timers sequentially.

It does not use:

* Threads
* Multiprocessing
* Asynchronous execution
* Parallel timer loading

A failure that raises an exception may interrupt discovery before
remaining timers are processed.

### 7.10 Current Implementation Scope

The module supports local systemd discovery.

It does not implement:

* Remote host discovery
* Multi-user aggregation
* Automatic privilege escalation
* Discovery result caching
* Persistent task storage
* Timer installation
* Service lifecycle management

These capabilities are outside the current implementation.

---

## 8. Architectural Boundaries

### 8.1 Responsibilities

The Discovery module is responsible for:

* Selecting the systemd discovery scope
* Enumerating timer unit names
* Coordinating timer configuration loading
* Retrieving runtime scheduling metadata
* Associating metadata with timer objects
* Delegating task construction
* Collecting successfully discovered tasks

### 8.2 Excluded Responsibilities

The module does not perform:

* Systemd unit-file parsing
* Service configuration construction
* Directive validation
* Duplicate directive validation
* Cron compatibility evaluation
* Calendar expression conversion
* Systemd unit installation
* Systemd unit modification
* Service activation or deactivation
* Configuration persistence
* GUI presentation

### 8.3 Relationship to Other Components

The Discovery module depends on the Loader for command execution,
timer loading, and task construction.

It depends on the Parsers module for runtime metadata retrieval.

It returns objects defined by the Models module.

The resulting task objects may be consumed by other TaskScheduler
components.

Discovery does not determine whether a task can be converted
into cron.

That responsibility belongs to the Compatibility and conversion
components.

---

## 9. Architectural Invariants

### 9.1 Read-Only Discovery

Discovery shall not install, modify, enable, disable, start,
or stop systemd units.

### 9.2 Explicit Scope Selection

Discovery shall operate within the systemd scope selected
by the caller.

User-level and system-level results shall not be implicitly
combined.

### 9.3 User Scope Default

The default discovery scope shall remain the current user's
systemd instance unless explicitly overridden.

### 9.4 Timer Identity Preservation

Discovered timer names shall retain their `.timer` suffix.

The Discovery module shall not rename timer units.

### 9.5 Delegated Command Execution

Systemd command execution shall remain delegated to
`run_systemd()`.

The Discovery module shall not independently implement
command execution or privilege escalation.

### 9.6 Delegated Configuration Loading

Timer configuration loading shall remain delegated to
`load_timer_unit()`.

Discovery shall not duplicate unit parsing responsibilities.

### 9.7 Delegated Task Construction

Construction of `SystemdTask` objects shall remain delegated
to `load_systemd_task()`.

### 9.8 Optional Runtime Metadata

Missing runtime metadata shall not independently prevent
an otherwise loadable timer from being processed.

### 9.9 Runtime Metadata Association

Runtime metadata shall be associated with the timer identified
by the matching timer unit name.

### 9.10 Invalid Timer Exclusion

Timers for which `load_timer_unit()` returns a false value
shall not be passed to task construction.

### 9.11 Invalid Task Exclusion

False results returned by `load_systemd_task()` shall not be
included in the discovered task collection.

### 9.12 Discovery Result Integrity

The returned collection shall contain only successfully
constructed `SystemdTask` objects.

### 9.13 No Persistent Discovery State

Discovery shall not maintain persistent task collections
between invocations.

Each invocation shall obtain discovery information from the
supporting systemd components.

### 9.14 Separation of Discovery and Validation

Successful discovery shall not imply that a task is valid,
editable, installable, or cron-compatible.

Those determinations shall remain the responsibility of
their respective components.

---

## 10. Documentation

### 10.1 Navigation

* ../README.md
* ../../README.md

### 10.2 Related Documents

* Loader.md
* Models.md
* Parsers.md
* Compatibility.md

Additional related documentation should be linked as the
corresponding modules are documented.

---