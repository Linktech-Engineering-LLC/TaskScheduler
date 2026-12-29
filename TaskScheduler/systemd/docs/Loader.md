# Systemd Loader

**Title:** Systemd Loader  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Source:** `TaskScheduler/systemd/loader.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Unit Resolution and Command Execution](#5-unit-resolution-and-command-execution)
6. [Configuration Loading and Merging](#6-configuration-loading-and-merging)
7. [Task Construction Workflow](#7-task-construction-workflow)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Loader module provides the primary interface for
loading existing systemd timer and service configurations into
TaskScheduler.

It resolves unit file locations, parses base configuration files,
discovers and processes drop-in configurations, and constructs
structured systemd models.

The module also retrieves runtime properties from the systemd
service manager and coordinates construction of unified task objects.

The Loader supports both user-level and system-level systemd
operations.

Discovery and loading are read-only with respect to systemd
configuration and service state.

---

## 2. Purpose

The Loader establishes a consistent mechanism for translating
existing systemd configuration and runtime information into
TaskScheduler's internal data models.

Its primary responsibilities include:

* Centralizing systemd command execution
* Supporting user-level and system-level operations
* Resolving actual unit file locations
* Loading timer and service configurations
* Separating file parsing from model construction
* Incorporating drop-in configuration overrides
* Preserving configuration metadata through supporting components
* Associating timer and service configurations
* Constructing unified scheduling descriptors

The module delegates configuration parsing and model construction
to specialized components.

It does not install, modify, enable, disable, start, or stop
systemd units.

---

## 3. Architecture

The Loader operates between the systemd service manager,
configuration parsing components, and TaskScheduler's internal
models.

### 3.1 Loading Architecture

```text
                 Systemd Loader
                       |
          +------------+------------+
          |                         |
          v                         v
    Command Execution         Unit Resolution
          |                         |
          v                         v
     PythonTools.net            FragmentPath
          |                         |
          +------------+------------+
                       |
                       v
                Unit File Parsing
                       |
                       v
                Drop-in Discovery
                       |
                       v
                Section Merging
                       |
                       v
                 Model Builders
                       |
             +---------+---------+
             |                   |
             v                   v
      SystemdTimerUnit    SystemdServiceUnit
             |                   |
             +---------+---------+
                       |
                       v
               Schedule Descriptor
                       |
                       v
                  SystemdTask
```

The diagram represents the logical relationships between
components.

Actual task construction is coordinated by
`load_systemd_task()`.

### 3.2 Dependencies

| Dependency | Purpose |
|---|---|
| `Path` | Filesystem path representation |
| `local_command()` | Executes local commands |
| `sudo_run()` | Executes commands through PythonTools |
| `parse_systemd_unit()` | Parses base systemd unit files |
| `parse_dropins()` | Parses drop-in configuration files |
| `merge_unit_sections()` | Combines base and drop-in sections |
| `merge_file_comments()` | Combines file-level comments |
| `build_timer_unit()` | Constructs timer models |
| `build_service_unit()` | Constructs service models |
| `build_schedule_descriptor()` | Constructs unified scheduling metadata |
| `find_dropins()` | Discovers drop-in configuration files |
| `ParsedUnitSection` | Represents parsed configuration sections |
| `SystemdTimerUnit` | Represents timer configurations |
| `SystemdServiceUnit` | Represents service configurations |
| `SystemdTask` | Represents complete systemd tasks |

### 3.3 Design Principle

The Loader separates three concerns:

1. System interaction through command execution and unit resolution.
2. Configuration interpretation through parsing and merging.
3. Model construction through specialized builder functions.

The Loader coordinates these operations but delegates their
detailed implementation.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
|---|---|
| `run_systemd()` | Executes systemd commands |
| `resolve_unit_path()` | Resolves unit fragment paths |
| `get_systemctl_show()` | Retrieves systemd properties |
| `load_timer_unit()` | Loads timer configurations |
| `load_service_unit()` | Loads service configurations |
| `load_systemd_task()` | Constructs unified task objects |

### 4.2 run_systemd()

```python
def run_systemd(
    cmd: str,
    user: bool,
    sudo_password: str | None,
    logger=None,
)
```

Provides a unified execution interface for systemd commands.

When `user=True`, command execution is delegated to:

```python
local_command(cmd, logger=logger)
```

When `user=False`, execution is delegated to:

```python
sudo_run(cmd, sudo_password, logger=logger)
```

The function returns three values:

```python
out, code, err
```

For system-level execution, these values are extracted from
the result returned by `sudo_run()`.

The Loader does not independently implement privilege escalation.

### 4.3 resolve_unit_path()

```python
def resolve_unit_path(
    name: str,
    user: bool,
    sudo_password: str | None,
    logger=None,
) -> Path | None
```

Resolves the filesystem location of a systemd unit.

The function queries the systemd service manager using:

```bash
systemctl show UNIT_NAME -p FragmentPath
```

For user-level operations, the command includes `--user`.

The returned `FragmentPath` value identifies the unit's base
configuration file.

An empty or unrecognized response results in `None`.

### 4.4 get_systemctl_show()

```python
def get_systemctl_show(
    name: str,
    user: bool,
    sudo_password: str | None,
    logger=None,
) -> dict[str, str]
```

Retrieves systemd properties for a specified unit.

The function executes:

```bash
systemctl show UNIT_NAME
```

The output is parsed into a dictionary of property names and values.

For example:

```python
{
    "Id": "example.timer",
    "LoadState": "loaded",
    "ActiveState": "active",
}
```

The example is illustrative.

If command execution returns a nonzero exit code, the function
logs the failure when a logger is available and returns an
empty dictionary.

### 4.5 load_timer_unit()

```python
def load_timer_unit(
    name: str,
    user: bool,
    sudo_password: str | None,
    logger=None,
) -> SystemdTimerUnit | None
```

Loads an existing systemd timer configuration.

The function:

1. Resolves the timer's base unit path.
2. Verifies that the path exists.
3. Parses the base unit file.
4. Discovers associated drop-in files.
5. Parses the discovered drop-ins.
6. Extracts the base `[Timer]` section.
7. Creates an empty section when necessary.
8. Merges the base section with drop-in configuration.
9. Constructs a `SystemdTimerUnit`.

If the unit path cannot be resolved or does not exist,
the function returns `None`.

### 4.6 load_service_unit()

```python
def load_service_unit(
    name: str,
    user: bool,
    sudo_password: str | None,
    logger=None,
) -> SystemdServiceUnit | None
```

Loads an existing systemd service configuration.

The function follows the same general loading process as
`load_timer_unit()`.

However, it operates on the `[Service]` section and constructs
a `SystemdServiceUnit`.

If the base service path cannot be resolved or does not exist,
the function returns `None`.

### 4.7 load_systemd_task()

```python
def load_systemd_task(
    timer: SystemdTimerUnit,
    user: bool,
    sudo_password: str | None,
    logger=None,
) -> SystemdTask | None
```

Constructs a complete TaskScheduler systemd task from an
existing timer.

The function:

1. Determines the associated service name.
2. Loads the service configuration.
3. Parses the timer's base configuration.
4. Discovers and parses timer drop-ins.
5. Merges the timer configuration.
6. Merges file-level comments.
7. Retrieves systemd runtime properties.
8. Constructs a unified schedule descriptor.
9. Returns a `SystemdTask`.

The function returns `None` if the associated service
cannot be loaded.

---

## 5. Unit Resolution and Command Execution

### 5.1 FragmentPath Resolution

Systemd unit files may exist in multiple locations depending
on installation method and execution scope.

Rather than assuming a fixed directory, the Loader queries
systemd for the unit's `FragmentPath`.

For example:

```bash
systemctl --user show example.timer -p FragmentPath
```

The response may resemble:

```text
FragmentPath=/home/user/.config/systemd/user/example.timer
```

The Loader extracts the path following the first equals sign.

### 5.2 Path Conversion

The extracted path is converted into a `Path` object.

```python
return Path(path) if path else None
```

Whitespace surrounding the path is removed.

An empty path results in `None`.

### 5.3 Path Validation

The loading functions verify that the resolved path exists.

```python
if not timer_path or not timer_path.exists():
    return None
```

The same validation is performed for service units.

The Loader does not independently verify file readability
before invoking the parser.

### 5.4 User-Level Command Execution

When `user=True`, the Loader uses `local_command()`.

The caller constructs commands containing `--user` where
appropriate.

For example:

```bash
systemctl --user show example.timer
```

### 5.5 System-Level Command Execution

When `user=False`, the Loader delegates command execution
to `sudo_run()`.

The optional `sudo_password` parameter is passed directly
to the execution function.

The Loader does not independently determine whether elevated
privileges are required.

### 5.6 Resolution Limitations

The current implementation:

* Does not inspect the command exit code during path resolution
* Does not validate the returned property name
* Does not verify that the resolved path is a regular file
* Does not provide fallback directory searches
* Does not resolve unit aliases independently

Unit location information is obtained from systemd.

---

## 6. Configuration Loading and Merging

### 6.1 Base Configuration Parsing

Base unit files are parsed using:

```python
parse_systemd_unit(unit_path)
```

The parser returns a structured representation containing
configuration sections and associated metadata.

The Loader does not directly parse individual directive values.

### 6.2 Drop-in Discovery

Additional configuration files are discovered using:

```python
find_dropins(name, logger)
```

The resulting paths are passed to:

```python
parse_dropins(dropin_paths, logger)
```

Drop-in discovery and parsing are delegated to supporting modules.

The Loader does not independently determine drop-in precedence.

### 6.3 Timer Section Extraction

Timer loading retrieves:

```python
parsed_base.sections.get("Timer")
```

If the section does not exist, an empty `ParsedUnitSection`
is created.

```python
ParsedUnitSection(
    name="Timer",
    entries={},
    comments_before=[],
    comments_inline={},
)
```

This allows section merging to proceed with a consistent model.

### 6.4 Service Section Extraction

Service loading retrieves:

```python
parsed_base.sections.get("Service")
```

If the section is absent, an empty service section is constructed.

The Loader does not reject the unit solely because the
expected section is missing.

### 6.5 Section Merging

Base sections and parsed drop-ins are combined through:

```python
merge_unit_sections(
    base_section,
    parsed_dropins,
)
```

The resulting merged section is passed to the appropriate
model builder.

The detailed merging rules are implemented by the Builder module.

### 6.6 File-Level Comment Merging

During complete task construction, file-level comments
are merged using:

```python
merge_file_comments(
    parsed_base,
    parsed_dropins,
)
```

The merged comments are supplied to the schedule
descriptor builder.

The Loader delegates comment-merging behavior to the Builder.

### 6.7 Model Construction

Timer models are constructed using:

```python
build_timer_unit(
    name,
    parsed_base,
    merged_timer,
)
```

Service models are constructed using:

```python
build_service_unit(
    name,
    parsed_base,
    merged_service,
)
```

The Loader does not directly populate individual model fields.

That responsibility belongs to the Builder functions.

---

## 7. Task Construction Workflow

### 7.1 Service Association

A timer may explicitly identify its associated service through
the `Unit` directive.

The Loader determines the service name using:

```python
svc_name = timer.unit or timer.name.replace(
    ".timer",
    ".service",
)
```

An explicitly configured service takes precedence.

Otherwise, the service name is derived from the timer name.

### 7.2 Service Loading

The associated service is loaded using:

```python
load_service_unit(
    svc_name,
    user,
    sudo_password,
    logger,
)
```

If the service cannot be loaded, task construction stops
and returns `None`.

### 7.3 Timer Reprocessing

After loading the service, the Loader parses the timer's
base configuration again.

```python
parsed_base = parse_systemd_unit(
    timer.fragment_path
)
```

It then discovers and parses the timer's drop-ins.

This provides the parsed configuration required for
schedule descriptor construction.

### 7.4 Timer Section Merging

The base `[Timer]` section is merged with the parsed drop-ins.

If the base section is absent, an empty `ParsedUnitSection`
is created before merging.

The merged section is used to construct the schedule descriptor.

### 7.5 File-Level Comment Preservation

File-level comments are collected through:

```python
merge_file_comments(
    parsed_base,
    parsed_dropins,
)
```

The resulting comment collection is supplied to the
schedule descriptor builder.

### 7.6 Runtime Property Retrieval

The Loader retrieves systemd properties using:

```python
get_systemctl_show(
    timer.name,
    user,
    sudo_password,
    logger,
)
```

The returned dictionary contains systemd properties
available for the timer.

If the command fails, an empty dictionary is returned.

### 7.7 Schedule Descriptor Construction

The unified schedule descriptor is constructed using:

```python
schedule = build_schedule_descriptor(
    merged_timer=merged_timer,
    show_output=show_output,
    file_comments=merged_file_comments,
    dropins=dropin_paths,
    fragment_path=timer.fragment_path,
)
```

The descriptor combines:

* Merged timer configuration
* Systemd runtime properties
* File-level comments
* Drop-in file paths
* Base fragment path

The detailed descriptor structure is defined by the Models module.

### 7.8 Final Task Construction

The Loader returns:

```python
SystemdTask(
    timer=timer,
    service=service,
    schedule=schedule,
)
```

The resulting task associates the loaded timer,
its corresponding service, and the unified schedule descriptor.

---

## 8. Implementation Considerations

### 8.1 Command Result Handling

`run_systemd()` returns command output, exit status,
and standard error.

Individual callers determine how these values are handled.

`get_systemctl_show()` explicitly checks the exit code.

`resolve_unit_path()` does not.

### 8.2 Error Propagation

The Loader does not provide comprehensive exception handling.

Exceptions raised by:

* Command execution
* Filesystem access
* Configuration parsing
* Drop-in processing
* Section merging
* Model construction

may propagate to the caller.

### 8.3 Missing Unit Sections

The Loader creates empty section models when the expected
`[Timer]` or `[Service]` section is absent.

This permits the merging process to continue.

The Loader does not independently validate whether the
resulting configuration is semantically valid.

### 8.4 Drop-in Scope

The Loader passes the unit name to:

```python
find_dropins(name, logger)
```

The selected `user` scope is not passed explicitly.

Consequently, drop-in discovery depends on the behavior
of `find_dropins()`.

Scope-aware drop-in discovery should be verified in the
Parsers implementation.

### 8.5 Command Construction

Systemd commands are constructed using string interpolation.

For example:

```python
cmd += f"show {name}"
```

The Loader does not independently validate or escape unit names.

Callers and command execution utilities must therefore
establish appropriate input-handling guarantees.

### 8.6 Service Name Derivation

When a timer does not explicitly identify its associated unit,
the Loader uses:

```python
timer.name.replace(".timer", ".service")
```

This replaces every occurrence of `.timer` in the name.

It is not restricted to replacing only the final suffix.

### 8.7 Runtime Metadata Failure

If `get_systemctl_show()` fails, it returns:

```python
{}
```

Task construction continues using the empty property mapping,
provided subsequent operations succeed.

### 8.8 Configuration Preservation

The Loader supplies parsed base configuration, merged sections,
comments, and drop-in references to supporting builders.

Actual preservation of individual directives and comments
depends on the Builder and Models implementations.

The Loader does not independently verify round-trip fidelity.

### 8.9 Logging

The Loader uses the optional logger to record:

* Resolved unit paths
* Command output
* Service identity information
* Systemctl property retrieval failures
* Parsed systemctl properties

Logging is conditional on a logger being supplied.

### 8.10 Current Implementation Scope

The Loader does not implement:

* Remote systemd execution
* Configuration persistence
* Unit installation
* Unit removal
* Service lifecycle management
* Automatic privilege escalation
* Configuration validation
* Cron compatibility evaluation

These responsibilities belong to other components
or future development stages.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

The Loader is responsible for:

* Coordinating systemd command execution
* Resolving unit fragment paths
* Loading existing timer and service configurations
* Coordinating base and drop-in parsing
* Merging relevant configuration sections
* Retrieving systemd runtime properties
* Associating timers with services
* Constructing unified task representations

### 9.2 Excluded Responsibilities

The Loader does not perform:

* GUI presentation
* Cron schedule conversion
* Cron compatibility evaluation
* Directive policy enforcement
* Directive value validation
* Configuration editing
* Configuration persistence
* Systemd unit installation
* Systemd lifecycle operations
* Remote host management

### 9.3 Relationship to Other Components

The Loader uses the Builder module for configuration parsing,
merging, and unit model construction.

It uses the Parsers module for drop-in discovery.

It uses the Models module for task representations and
schedule descriptor construction.

It uses PythonTools for command execution.

The Discovery module invokes Loader functions when enumerating
existing systemd tasks.

---

## 10. Architectural Invariants

### 10.1 Read-Only Loading

Loading operations shall not modify systemd unit files
or change systemd service state.

### 10.2 Explicit Execution Scope

Systemd command execution shall respect the selected
user-level or system-level scope.

### 10.3 Delegated Command Execution

Systemd commands shall be executed through the
PythonTools command execution interfaces.

The Loader shall not independently implement subprocess
management or privilege escalation.

### 10.4 Systemd-Resolved Unit Locations

Unit file locations shall be obtained through systemd
rather than assumed from fixed directory paths.

### 10.5 Missing Unit Handling

Units whose fragment paths cannot be resolved or whose
files do not exist shall not produce constructed unit models.

### 10.6 Delegated Parsing

Systemd unit-file parsing shall remain delegated to
the Builder parsing functions.

### 10.7 Drop-in Integration

Discovered drop-in configurations shall be incorporated
into the relevant merged configuration sections.

### 10.8 Section Model Consistency

Missing base `[Timer]` or `[Service]` sections shall be
represented by empty `ParsedUnitSection` objects before merging.

### 10.9 Delegated Model Construction

Timer and service models shall be constructed through
their corresponding Builder functions.

### 10.10 Explicit Service Association

An explicitly configured timer `Unit` value shall take
precedence over the derived service name.

### 10.11 Required Service Resolution

A complete `SystemdTask` shall not be constructed when
the associated service cannot be loaded.

### 10.12 Schedule Descriptor Association

A constructed `SystemdTask` shall contain a schedule
descriptor derived from the merged timer configuration
and available runtime metadata.

### 10.13 Configuration Metadata Preservation

Available configuration comments and drop-in references
shall be supplied to the schedule descriptor builder.

### 10.14 Runtime Metadata Independence

Failure to retrieve systemctl properties shall not
automatically prevent task construction.

### 10.15 Separation of Loading and Validation

Successful configuration loading shall not imply that
the configuration is valid, editable, installable,
or cron-compatible.

### 10.16 No Persistent Loader State

The Loader shall not maintain persistent unit or task
collections between invocations.

### 10.17 Scope Consistency

Unit resolution, command execution, configuration loading,
and drop-in discovery should operate within a consistent
systemd scope.

The current drop-in discovery interface does not explicitly
receive the selected scope and requires further verification.

### 10.18 Configuration Fidelity

Loading and merging should preserve configuration information
required for subsequent editing and serialization.

The Loader delegates this responsibility to the Builder
and Models components.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Builder.md
* Discovery.md
* Models.md
* Parsers.md
* Compatibility.md

Additional related documentation should be linked as the
corresponding modules are documented.

---