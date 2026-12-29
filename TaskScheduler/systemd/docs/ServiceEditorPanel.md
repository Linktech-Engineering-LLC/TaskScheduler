# Systemd Service Editor Panel

**Title:** Systemd Service Editor Panel  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** Python 3.10+, PySide6, PythonTools  
**Source:** `TaskScheduler/systemd/service_editor_panel.py`  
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
6. [Model Loading and Extraction](#6-model-loading-and-extraction)
7. [Service Type and Scope Handling](#7-service-type-and-scope-handling)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Service Editor Panel provides a PySide6 interface for editing
configuration represented by `SystemdServiceUnit`.

The panel organizes service settings into five tabs, supports dedicated
editors for unit dependencies, service options, and resource controls,
and provides fields for execution commands, working directory, identity,
and environment variables.

The panel converts an existing model into editable controls through
`set_service()` and reconstructs a model through `get_service()`.

It does not read, write, enable, start, or stop systemd units.

---

## 2. Purpose

The module provides a focused GUI boundary for systemd service configuration.

Its responsibilities include:

* Presenting service configuration in a predictable tab order
* Displaying service type descriptions through tooltips
* Supporting single-command and multiline `ExecStart` editing
* Providing reusable parameter editors for unit, service, and resource directives
* Editing environment assignments
* Enabling or disabling identity controls by scope
* Populating controls from an existing service model
* Returning an updated or newly constructed `SystemdServiceUnit`
* Preserving fields outside the edited subset when replacing an existing model

Persistence, unit validation, and service lifecycle operations are outside
this module.

---

## 3. Architecture

### 3.1 Editor Workflow

The `ServiceEditorPanel` creates controls in `build_ui()`. An external
caller can select scope using `set_scope()` and populate the editor
using `set_service()`. The caller retrieves a model using `get_service()`.

The panel uses `ServiceParameterEditor` instances to manage directive
collections and `adjust_plain_text_height()` for multiline sizing.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `dataclasses.replace` | Copies an existing model with edited values |
| `pathlib.Path` | Represents working directory and new fragment path |
| `PySide6.QtCore.Qt` | Alignment and item-data roles |
| `PySide6.QtWidgets` | Editor controls, layouts, tabs, and warning dialogs |
| `PythonTools.gui.adjust_plain_text_height` | Adjusts multiline editor height |
| `UNIT_DEFINITIONS` | Available unit parameters |
| `SERVICE_OPTION_DEFINITIONS` | Available service options |
| `RESOURCE_DEFINITIONS` | Available resource parameters |
| `ServiceParameterEditor` | Reusable directive editor |
| `SystemdServiceUnit` | Input and output data model |

### 3.3 Design Principle

The panel edits an in-memory representation rather than performing
system operations. Existing model fields not explicitly replaced by
`get_service()` remain available through `dataclasses.replace()`.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `SERVICE_TYPE_TOOLTIPS` | Explanations for supported service types |
| `ServiceEditorPanel` | Main GUI widget |
| `build_ui()` | Creates tabs, controls, layouts, and signals |
| `set_scope()` | Controls user/group editability |
| `set_service()` | Populates controls from a service model |
| `get_service()` | Extracts edited values into a service model |
| `_service_type_changed()` | Switches execution-command editor modes |
| `_get_multiline_commands()` | Extracts nonempty multiline commands |
| `_adjust_exec_start_height()` | Resizes multiline command input |
| `_adjust_environment_height()` | Resizes environment input |

### 4.2 SERVICE_TYPE_TOOLTIPS

The mapping provides descriptions for these service types:

* `simple`
* `exec`
* `oneshot`
* `forking`
* `notify`
* `dbus`
* `idle`

Each is added to `type_combo`, with its description assigned as item
tooltip data. The combo box also has a general tooltip.

### 4.3 ServiceEditorPanel

```python
class ServiceEditorPanel(QWidget):
    def __init__(self, parent=None):
        ...
```

The constructor initializes `_service` to `None`, sets
`_previous_service_type` to `simple`, and invokes `build_ui()`.

### 4.4 build_ui()

```python
def build_ui(self) -> None:
```

Creates the complete tab layout, control groups, parameter editors,
height constraints, tooltips, and signal connections.

### 4.5 set_scope()

```python
def set_scope(self, user_scope: bool) -> None:
```

Enables `user_edit` and `group_edit` only when `user_scope=False`.
This method changes control availability, not the underlying model.

### 4.6 set_service()

```python
def set_service(self, service: SystemdServiceUnit) -> None:
```

Stores the supplied service and populates editable fields.
Signals from the type combo box are temporarily blocked while the
service type and command inputs are loaded.

### 4.7 get_service()

```python
def get_service(self) -> SystemdServiceUnit:
```

Reads controls and either returns a replacement of the existing
service model or constructs a new `SystemdServiceUnit` with placeholder
identity fields.

### 4.8 Private Helpers

```python
def _service_type_changed(self, service_type: str) -> None:
def _get_multiline_commands(self) -> list[str]:
def _adjust_exec_start_height(self) -> None:
def _adjust_environment_height(self) -> None:
```

These methods coordinate command-mode changes and multiline sizing.

---

## 5. User Interface Organization

### 5.1 Tab Order

The `service_tabs` widget contains five tabs in this exact order:

1. Configuration
2. Units
3. Service
4. Resource
5. Environment

The Configuration tab is selected initially.

### 5.2 Configuration Tab

The `Service Configuration` group contains:

| Control | Model field |
| --* | --* |
| `type_combo` | `type` |
| `exec_start_stack` | `exec_start` |
| `working_directory_edit` | `working_directory` |
| `user_edit` | `user` |
| `group_edit` | `group` |

The command stack contains a `QLineEdit` for ordinary single-command
editing and a `QPlainTextEdit` for `oneshot` multiline commands.

### 5.3 Units Tab

The Units tab contains a `ServiceParameterEditor` initialized with
`UNIT_DEFINITIONS`. Its list receives a fixed height calculated for
four rows, using font metrics, frame width, and padding.

**Current limitation:** `set_service()` and `get_service()` do not
populate or extract `unit_editor` values. The displayed Units editor
is therefore not yet connected to the service model round trip.

### 5.4 Service Tab

The Service tab contains `service_options_editor`, initialized with
`SERVICE_OPTION_DEFINITIONS`.

The list height is calculated from six rows. A source comment mentions
eight parameters, but the implemented multiplier is six.

The editor handles restart options, execution limits, output settings,
and `ExecStartPre`/`ExecStartPost` commands.

### 5.5 Resource Tab

The Resource tab uses `RESOURCE_DEFINITIONS` and a list height
calculated for four rows. It edits `Nice`, `CPUWeight`, `IOWeight`,
and `MemoryMax`.

### 5.6 Environment Tab

The Environment tab contains a multiline `QPlainTextEdit` with
`NAME=value` examples. Each nonblank line is interpreted as one
environment assignment during extraction.

### 5.7 Layout Sizing

The panel uses fixed parameter-list heights and top-aligned editors.
Multiline command and environment editors adjust their heights through
`adjust_plain_text_height()`, with an eight-line maximum.

---

## 6. Model Loading and Extraction

### 6.1 Loading an Existing Service

`set_service()` stores the input in `_service`, loads its type and
execution commands, selects the appropriate command editor, and
populates working directory, user, group, resource, service option,
and environment controls.

### 6.2 ExecStart Extraction

For `Type=oneshot`, each nonblank line in the multiline editor becomes
an entry in `exec_start` after stripping whitespace.

For other types, the single-line command becomes a one-item list, or
an empty list if the field is blank.

### 6.3 Environment Extraction

The panel processes nonblank lines using the first equals sign:

```python
name, value = line.split("=", 1)
```

It strips the variable name but retains the remainder of the value.
Lines without `=` or with empty names raise `ValueError`.

Repeated names overwrite earlier values in the resulting dictionary.

### 6.4 Working Directory

A nonblank working-directory field is converted to `Path`.
A blank field becomes `None`. The path is not checked for existence.

### 6.5 Resource Values

`Nice`, `CPUWeight`, and `IOWeight` are converted to integers when
provided. `MemoryMax` remains a string or `None`.

Invalid integer strings can raise `ValueError`.

### 6.6 Service Options

Scalar options are obtained through `get_scalar()`. The
`ExecStartPre` and `ExecStartPost` lists are obtained through
`get_commands()`.

### 6.7 Existing Model Preservation

When `_service` is not `None`, the method uses:

```python
replace(self._service, ...)
```

This preserves model fields not included among the explicit replacements,
including identity metadata, documentation, unit dependencies, and
unsupported directives. It is a dataclass replacement, not a deep copy.

### 6.8 New Model Construction

Without an existing service, the method constructs a new model with:

```python
name=""
fragment_path=Path()
description=None
```

These are placeholder values. The panel does not assign a final unit
name or destination path.

---

## 7. Service Type and Scope Handling

### 7.1 Initial Type

The initial service type is `simple`, and the single-line command
editor is displayed.

### 7.2 Switching to Oneshot

When the type changes to `oneshot`, the current single-line command,
if nonblank, is placed in the multiline editor. The multiline editor
becomes visible and its height is adjusted.

### 7.3 Switching Away from Oneshot

When leaving `oneshot`, the helper reads nonblank multiline commands.
If more than one command exists, a warning dialog explains that only
`oneshot` supports multiple `ExecStart` commands in this interface.

The combo box is reset to `oneshot` and the transition is rejected.
Otherwise, the first command is copied into the single-line editor.

### 7.4 Scope Selection

```python
panel.set_scope(user_scope=True)
```

Disables the User and Group controls.

```python
panel.set_scope(user_scope=False)
```

Enables them.

The method does not clear existing values or enforce scope during
`get_service()`. A disabled control can still contain a value that
will be returned in the model.

### 7.5 Height Adjustment

`_adjust_exec_start_height()` sizes the multiline command editor
between one and eight lines, then updates the stack height when
that editor is visible.

`_adjust_environment_height()` uses a two-line minimum when empty,
a one-line minimum when populated, and an eight-line maximum.

---

## 8. Implementation Considerations

### 8.1 Units Editor Round Trip

The Units editor is created and displayed, but its values are not
loaded from or written back to the model in this implementation.
This is a functional integration gap, not a completed feature.

### 8.2 Service Type Recognition

`setCurrentText()` does not add unknown service types to the combo box.
A service type outside the defined options may not be represented
faithfully by the visible control.

### 8.3 Multiple Commands

The GUI restricts multiple main `ExecStart` commands to `oneshot`.
This is enforced during type transitions, not by a general validator
inside `get_service()`.

### 8.4 Environment Validation

The panel validates the presence of `=` and a nonempty name but does
not fully validate systemd environment assignment syntax or escaping.

### 8.5 Resource Validation

Integer conversion occurs without directive-specific range checks.
The parameter editor may perform additional validation, but its
implementation is outside this module.

### 8.6 Scope Behavior

Scope controls only the enabled state of User and Group widgets.
It does not clear values or alter unit scope in the model.

### 8.7 Metadata Preservation

`replace()` preserves fields not explicitly replaced for existing
services. New services rely on model defaults and placeholder identity.

### 8.8 Mutable Values

`dataclasses.replace()` does not deep-copy unchanged mutable fields.
The caller should not assume a completely independent object graph.

### 8.9 UI Height and Layout

Fixed list heights reduce layout variability. Dynamic multiline heights
are capped. The module does not implement tab-content-driven resizing.

### 8.10 Error Presentation

The type transition uses `QMessageBox.warning()`. Exceptions from
`get_service()`, including invalid environment assignments or integer
conversion, are not caught or displayed by this panel.

### 8.11 No Persistence

Returning a `SystemdServiceUnit` does not save a file, reload systemd,
or change a service's enabled or active state.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Building and arranging service configuration controls
* Presenting contextual tooltips
* Loading editable fields from `SystemdServiceUnit`
* Extracting a service model from control values
* Handling command-editor mode transitions
* Adjusting control availability by scope
* Preserving unrelated fields in existing models

### 9.2 Excluded Responsibilities

* Systemd command execution
* Unit discovery or parsing
* Unit-file serialization and persistence
* Service installation, enablement, or startup
* Complete directive semantic validation
* Cron compatibility evaluation
* Remote host management

### 9.3 Relationship to Other Components

The Models module defines `SystemdServiceUnit`.
The GUI module provides directive definitions and `ServiceParameterEditor`.
PythonTools supplies the multiline height utility.
Higher-level orchestration is responsible for applying returned models
to the rest of TaskScheduler.

---

## 10. Architectural Invariants

### 10.1 Model-Only Editing

The panel shall not directly modify systemd unit files or service state.

### 10.2 Stable Tab Order

Tabs shall remain Configuration, Units, Service, Resource, Environment.

### 10.3 Explicit Model Boundary

The panel shall consume and return `SystemdServiceUnit` objects.

### 10.4 Existing Metadata Preservation

Existing fields outside the edited subset shall remain preserved when
constructing a replacement model.

### 10.5 Unsupported Directive Preservation

Existing unsupported directives shall not be discarded by model extraction.

### 10.6 Single-Command Default

Non-oneshot service types shall use the single-command editor.

### 10.7 Oneshot Multiline Support

`oneshot` shall provide a multiline main command editor.

### 10.8 Transition Protection

The panel shall reject switching away from `oneshot` while more than
one nonblank main command remains configured.

### 10.9 Command Ordering

Multiline command extraction shall preserve the order of nonblank lines.

### 10.10 Scope-Dependent Controls

User and Group controls shall be disabled in user scope and enabled
in system scope.

### 10.11 Explicit Environment Assignments

Environment lines shall contain `=` and a nonempty variable name.

### 10.12 First-Equals Separation

Environment values shall retain additional equals signs after the first.

### 10.13 Typed Resource Fields

Numeric resource fields shall be represented as integers or `None`
in the returned model.

### 10.14 Bounded Multiline Layout

Multiline command and environment editors shall use bounded heights.

### 10.15 No Implicit Persistence

Model extraction shall not install or save a service.

### 10.16 New-Service Identity Delegation

The panel shall not invent a final unit name or fragment path for
new services.

### 10.17 Units Round-Trip Requirement

Unit dependency editing should be integrated with model loading and
extraction before the Units tab is considered functionally complete.

### 10.18 Validation Separation

Successful model extraction shall not imply that the resulting unit
is valid, installable, or executable.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* Loader.md
* Builder.md
* Directive_Policy.md
* Discovery.md

Additional related documentation should be linked as the corresponding
modules are documented.

---