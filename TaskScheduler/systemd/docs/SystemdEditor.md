# Systemd Task Editor

**Title:** Systemd Task Editor  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, Systemd Models, Service Editor Panel, Timer Editor Panel  
**Source:** `TaskScheduler/systemd/systemd_editor.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [User Interface Organization](#5-user-interface-organization)
6. [Task Model Construction](#6-task-model-construction)
7. [Validation Workflow](#7-validation-workflow)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Task Editor provides a PySide6 dialog for configuring a
systemd timer and its associated service as one TaskScheduler task.

The `SystemdJobEditor` combines a shared task identity area, timer
state controls, a `ServiceEditorPanel`, and a `TimerEditorPanel`.
It validates selected timer duration settings before accepting the
dialog and can construct an unsaved `SystemdTask` model from its controls.

The module does not install, persist, enable, disable, start, or stop
systemd units. Its current output is an in-memory task representation.

---

## 2. Purpose

The editor coordinates service and timer configuration while presenting
them as one scheduled task.

Its responsibilities include:

* Capturing a shared task name and description
* Presenting desired enabled and active timer states
* Hosting the service and timer editing panels
* Establishing the current user-level service scope
* Relaying calendar validation requests and results
* Checking timer duration validity before dialog acceptance
* Combining panel values into a `SystemdTask`
* Keeping model construction separate from installation

The editor does not own a pending-change collection. A unified
ChangeSet has been selected as a future application-level staging layer.

---

## 3. Architecture

### 3.1 Editor Workflow

The dialog contains an identity panel and two child editors. The user
edits configuration, optionally requests calendar validation through
the timer panel, and selects OK or Cancel.

On OK, `accept()` calls `_validate_before_accept()`. A successful
check delegates to `QDialog.accept()`; an unsuccessful check displays
a warning and leaves the dialog open.

A caller can subsequently invoke `get_systemd_task()` to construct
an unsaved task model from the current controls.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `Path` | Placeholder fragment path in constructed descriptor |
| `Qt`, `Signal` | Orientation, alignment, and validation signal |
| PySide6 widgets | Dialog, controls, layouts, splitters, warnings |
| `SystemdScheduleDescriptor` | Schedule metadata model |
| `SystemdTask` | Combined task model |
| `ServiceEditorPanel` | Service configuration editor |
| `TimerEditorPanel` | Timer configuration editor |

### 3.3 Design Principle

The dialog assembles a coherent in-memory task from separate service
and timer editors. Validation, staging, persistence, and systemd
execution remain distinct concerns.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `SystemdJobEditor` | Main systemd task dialog |
| `validationRequested` | Forwards timer validation requests |
| `__init__()` | Constructs identity, panels, and buttons |
| `accept()` | Gates dialog acceptance on duration validation |
| `get_systemd_task()` | Constructs an unsaved `SystemdTask` |
| `show_validation_result()` | Delegates display of validation feedback |
| `_validate_before_accept()` | Checks timer duration settings |

### 4.2 SystemdJobEditor

```python
class SystemdJobEditor(QDialog):
    validationRequested = Signal(list)
```

The class inherits `QDialog`. Its `validationRequested` signal accepts
a list and forwards requests emitted by `TimerEditorPanel`.

### 4.3 Constructor

```python
def __init__(self, parent=None):
```

The constructor sets the title to `Systemd Task Editor`, establishes
a minimum width of 1150 pixels, and initially sizes the dialog to
1150 by 540 pixels. It builds the identity controls, child panels,
and OK/Cancel button box.

### 4.4 accept()

```python
def accept(self) -> None:
```

Calls `_validate_before_accept()` and invokes the base dialog's
`accept()` only if validation succeeds.

### 4.5 get_systemd_task()

```python
def get_systemd_task(self) -> SystemdTask:
```

Obtains timer and service models from the child panels, applies the
shared identity fields, constructs a schedule descriptor, and returns
an unsaved `SystemdTask`.

### 4.6 show_validation_result()

```python
def show_validation_result(self, success: bool, message: str) -> None:
```

Forwards the validation result to `timer_panel.show_validation_result()`.

### 4.7 _validate_before_accept()

```python
def _validate_before_accept(self) -> bool:
```

Calls `timer_panel.validate_timer_durations()` and shows a warning
message when that function returns an invalid result.

---

## 5. User Interface Organization

### 5.1 Task Identity

The `Task Identity` group contains a horizontal splitter. Its left
side provides a task name and a multiline description. Its right side
contains timer state checkboxes.

### 5.2 Name Field

`name_edit` is a `QLineEdit` with placeholder `Backup_Databases`.
Its tooltip instructs users to enter a unique task name without
spaces or a unit extension.

The module does not itself enforce those naming rules.

### 5.3 Description Field

`description_edit` is a `QPlainTextEdit` sized for approximately two
lines. Its tooltip permits multiline input and describes later
normalization when generating unit descriptions.

This module strips surrounding whitespace but does not perform
normalization beyond that.

### 5.4 Timer State Controls

| Control | Intended meaning | Constructed value |
| --* | --* | --* |
| `enabled_box` | Enable timer at boot | `unit_state` = `enabled` or `disabled` |
| `active_box` | Start timer when changes are applied | `load_state` = `active` or `inactive` |

These checkboxes represent desired state in the newly constructed
schedule descriptor. They do not execute lifecycle operations.

### 5.5 Service and Timer Panels

The main horizontal splitter contains:

1. `ServiceEditorPanel`
2. `TimerEditorPanel`

Both panels receive equal stretch factors and cannot be collapsed.
The service panel is initialized in user scope:

```python
self.service_panel.set_scope(user_scope=True)
```

### 5.6 Dialog Buttons

The `QDialogButtonBox` provides OK and Cancel buttons. OK calls
the overridden `accept()` method; Cancel calls `reject()`.

### 5.7 Layout Considerations

Both horizontal splitters have visible styled handles. The identity
splitter gives the name/description side a 3:1 stretch preference over
the state side. The service/timer splitter uses 1:1 proportions.

---

## 6. Task Model Construction

### 6.1 Panel Extraction

The editor obtains its component models using:

```python
timer = self.timer_panel.get_timer()
service = self.service_panel.get_service()
```

Any exceptions raised by these methods are not caught here.

### 6.2 Shared Identity

The name and description are read and stripped. An empty description
becomes `None`.

The editor then assigns:

```python
timer.name = f"{name}.timer"
service.name = f"{name}.service"
timer.description = description
service.description = description
```

The method does not check whether the name is blank, already includes
a suffix, or conflicts with an existing unit.

### 6.3 Schedule Descriptor

The editor constructs a `SystemdScheduleDescriptor` using copied
calendar and monotonic collections from the timer model:

```python
calendar=timer.on_calendar.copy()
monotonic=timer.monotonic.copy()
```

It also transfers `accuracy_sec`, `randomized_delay_sec`, and
`persistent` from the timer model.

### 6.4 Desired State

The state checkboxes populate `unit_state` and `load_state` using
`enabled`/`disabled` and `active`/`inactive` strings, respectively.

These are desired values for the unsaved model, not values freshly
queried from systemd.

### 6.5 Placeholder Metadata

The descriptor is initialized with:

```python
fragment_path=Path()
dropins=[]
source_path=None
generated_by=None
comments=[]
timer_section_comments=[]
schedule_comments={}
```

Calendar and monotonic comment collections are also initialized empty.
The method does not preserve an existing schedule descriptor's source
paths, drop-ins, or comments.

### 6.6 Final Task

The result is:

```python
SystemdTask(timer=timer, service=service, schedule=schedule)
```

No filesystem writes or systemd commands occur.

---

## 7. Validation Workflow

### 7.1 Calendar Validation Signal

The timer panel's `validationRequested` signal is connected to the
dialog's matching signal:

```python
self.timer_panel.validationRequested.connect(
    self.validationRequested.emit
)
```

This delegates handling to an external listener.

### 7.2 Validation Feedback

External code may report a result through
`show_validation_result(success, message)`, which delegates its
display to the timer panel.

### 7.3 Acceptance Validation

On OK, `_validate_before_accept()` invokes:

```python
valid, message = self.timer_panel.validate_timer_durations()
```

When `valid` is false, the dialog displays `Invalid Timer Configuration`
with the supplied message and does not accept.

### 7.4 Validation Scope

The acceptance gate checks timer duration validation only.
This module does not independently validate:

* Task name syntax or uniqueness
* Service command correctness
* Environment assignments
* Unit dependency directives
* Full calendar expression semantics
* Unit installation readiness
* Cron compatibility

Other panels or application components may validate additional fields,
but their behavior is not established by this module alone.

---

## 8. Implementation Considerations

### 8.1 Current User Scope

The service panel is explicitly set to user scope. System-level scope
selection is not exposed by this dialog.

### 8.2 No Existing Task Loader

The supplied class has no `set_systemd_task()` method. The dialog can
construct a task but does not itself populate its controls from an
existing `SystemdTask`.

### 8.3 Identity Validation

The name field has guidance but no enforcement in this module.
An empty name produces `.timer` and `.service` identifiers.

### 8.4 Existing Metadata Fidelity

`get_systemd_task()` creates a new schedule descriptor with empty
comment and source metadata. Editing an existing task through a future
loading workflow will require explicit preservation of that metadata.

### 8.5 State Semantics

The editor stores desired active state in `load_state`. In systemd,
`LoadState` and `ActiveState` have different meanings. The model and
lifecycle layer should eventually distinguish them.

### 8.6 Service Association

The editor assigns matching timer and service names but does not
explicitly set `timer.unit` to the associated service name.

### 8.7 Dialog Acceptance Versus Model Extraction

`accept()` performs duration validation, while `get_systemd_task()`
can be called independently. The latter does not repeat that validation.

### 8.8 Model Mutability

The method assigns names and descriptions directly to the models
returned by child panels. Whether those are independent copies depends
on the child panel implementations.

### 8.9 Pending ChangeSet Integration

The planned unified ChangeSet should own pending task operations
across cron and systemd. This dialog should continue to return an
unsaved model, leaving staging, original-state preservation, change
consolidation, and installation to application-level components.

### 8.10 No Installation Side Effects

Neither the OK button nor `get_systemd_task()` installs or activates
a timer. The state checkboxes do not trigger systemd commands.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Hosting service and timer configuration panels
* Collecting shared task identity and desired timer state
* Relaying timer validation requests and results
* Gating dialog acceptance on timer duration validation
* Constructing an unsaved combined task model

### 9.2 Excluded Responsibilities

* Unit-file discovery and parsing
* Configuration persistence
* systemd daemon reload
* Timer enablement or activation
* ChangeSet ownership and consolidation
* Cron compatibility evaluation
* Remote or system-level management orchestration

### 9.3 Relationship to Other Components

`ServiceEditorPanel` and `TimerEditorPanel` provide their respective
configuration models. The Models module defines `SystemdTask` and
`SystemdScheduleDescriptor`. A future application-level Change Manager
will receive proposed tasks and stage them before explicit installation.

---

## 10. Architectural Invariants

### 10.1 Single Task Composition

The editor shall represent a timer and its associated service as one task.

### 10.2 Shared Identity

The task name and description shall be applied consistently to both models.

### 10.3 Explicit Unit Suffixes

Constructed timer and service names shall use `.timer` and `.service`.

### 10.4 User-Scope Default

The current dialog shall initialize service controls in user scope.

### 10.5 Separate Editing Panels

Service and timer configuration shall remain delegated to their panels.

### 10.6 No Implicit Installation

Accepting the dialog shall not install or activate systemd units.

### 10.7 Model Return Boundary

`get_systemd_task()` shall return an in-memory `SystemdTask`.

### 10.8 Timer Duration Gate

Dialog acceptance shall be blocked when timer duration validation fails.

### 10.9 External Calendar Validation

Calendar validation requests shall remain available through the dialog signal.

### 10.10 Delegated Validation Feedback

Validation results shall be forwarded to the timer panel for presentation.

### 10.11 Desired State Representation

Enabled and active controls shall express desired state without directly
changing runtime state.

### 10.12 Calendar Value Copy

The descriptor shall receive a copy of the timer calendar list.

### 10.13 Monotonic Value Copy

The descriptor shall receive a copy of the timer monotonic mapping.

### 10.14 Validation Separation

Dialog acceptance shall not imply full systemd configuration validity.

### 10.15 Explicit Metadata Preservation Requirement

Future editing of existing tasks must preserve required source metadata
rather than silently replacing it with empty placeholders.

### 10.16 Unified ChangeSet Ownership

Pending changes across cron and systemd shall belong to one application-level
ChangeSet, not to individual editor dialogs. This is a planned integration.

### 10.17 Explicit Apply Boundary

Staging a task shall remain distinct from applying it to the system.

### 10.18 No Hidden Lifecycle Operations

Model extraction shall not perform unit enablement, activation, or daemon reload.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* ServiceEditorPanel.md
* TimerEditorPanel.md
* Loader.md
* Discovery.md
* ScheduleConverter.md

Additional related documentation should be linked as the corresponding
modules are documented.

---