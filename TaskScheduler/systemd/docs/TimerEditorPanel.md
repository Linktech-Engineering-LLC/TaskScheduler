# Systemd Timer Editor Panel

**Title:** Systemd Timer Editor Panel  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools, Systemd Models, Schedule Builder  
**Source:** `TaskScheduler/systemd/timer_editor_panel.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Calendar Scheduling](#5-calendar-scheduling)
6. [Monotonic Scheduling](#6-monotonic-scheduling)
7. [Timer Options and Model Round Trip](#7-timer-options-and-model-round-trip)
8. [Validation and Implementation Considerations](#8-validation-and-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Timer Editor Panel provides a PySide6 interface for editing
systemd timer configuration represented by `SystemdTimerUnit`.

The panel organizes scheduling controls into Calendar, Monotonic, and
Options tabs. It supports predefined calendar expressions, a visual
schedule builder, a calendar validation preview, editable monotonic
triggers, and additional timer settings.

The panel reads an existing timer with `set_timer()` and returns an
in-memory timer model through `get_timer()`. It does not install,
write, enable, start, or stop systemd units.

---

## 2. Purpose

The module provides an editing boundary for timer-specific settings.

Its responsibilities include:

* Editing multiple `OnCalendar` expressions
* Adding predefined calendar aliases
* Translating visual schedule selections into calendar expressions
* Requesting external calendar validation and displaying feedback
* Managing configured monotonic triggers
* Validating timespan inputs through an injected validator
* Editing timer options and activated unit selection
* Preserving unedited model fields when updating an existing timer
* Returning new or updated `SystemdTimerUnit` objects

The editor is not responsible for systemd command execution,
configuration persistence, or pending ChangeSet ownership.

---

## 3. Architecture

### 3.1 Editor Workflow

The panel initializes three tabs and maintains an optional original
timer (`_timer`) and schedule descriptor (`_schedule`).

Calendar editing uses text input, presets, and `ScheduleBuilderDialog`.
Monotonic editing uses an internal dictionary and a list widget.
Timer options use checkboxes, text inputs, and a tri-state selection.

The caller may load an existing timer, inject a timespan validator,
request calendar validation, and retrieve the edited timer model.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `Callable` | Timespan validator type |
| `dataclasses.replace` | Preserve unedited fields of an existing timer |
| `Path` | Placeholder fragment path for new timers |
| `Qt`, `Signal` | Qt roles, alignment, and validation event |
| PySide6 widgets | Tabs, lists, forms, dialogs, and inputs |
| `adjust_plain_text_height()` | Bounded calendar editor height |
| `ScheduleBuilderDialog` | Visual schedule selection |
| `SystemdTimerUnit` | Editable timer model |
| `SystemdScheduleDescriptor` | Associated schedule metadata reference |
| `schedule_to_oncalendar()` | Converts shared selections into expressions |

### 3.3 Design Principle

The panel manages editable timer values and delegates specialized
validation and conversion to other components. Returning a model
is separate from staging or installing a timer.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `MONOTONIC_FIELDS` | Supported monotonic trigger keys |
| `MONOTONIC_TOOLTIPS` | Trigger descriptions |
| `MONOTONIC_LABELS` | Human-readable trigger labels |
| `CALENDAR_PRESETS` | Predefined calendar selections |
| `TimerEditorPanel` | Timer editing widget |
| `validationRequested` | Signal carrying calendar expression lists |
| `build_ui()` | Constructs controls and connects signals |
| `set_timer()` | Loads existing timer values |
| `get_timer()` | Extracts edited timer model |
| `get_calendar()` | Returns nonblank calendar lines |
| `get_monotonic()` | Copies monotonic values |
| `request_validation()` | Emits a validation request when calendar entries exist |
| `show_validation_result()` | Displays validation feedback |
| `open_schedule_builder()` | Appends converted builder selections |
| `set_edit_mode()` | Controls preview visibility |
| `validate_timer_durations()` | Validates three duration option fields |

### 4.2 MONOTONIC_FIELDS

```python
MONOTONIC_FIELDS = (
    "OnBootSec",
    "OnStartupSec",
    "OnActiveSec",
    "OnUnitActiveSec",
    "OnUnitInactiveSec",
)
```

These keys determine the available trigger selector options and
the order of items in the configured trigger list.

### 4.3 CALENDAR_PRESETS

The presets are Custom Selection, Minutely, Hourly, Daily, Weekly,
Monthly, Quarterly, Semiannually, and Yearly.

Each tuple contains a display label, expression value, and tooltip.
Custom Selection uses `None` and does not add an expression.

### 4.4 TimerEditorPanel

```python
class TimerEditorPanel(QWidget):
    validationRequested = Signal(list)
```

The constructor initializes model references, monotonic state, and
an optional external validator before calling `build_ui()`.

### 4.5 Public Methods

```python
def build_ui(self) -> None:
def set_timer(self, timer: SystemdTimerUnit,
              schedule: SystemdScheduleDescriptor) -> None:
def get_timer(self) -> SystemdTimerUnit:
def get_calendar(self) -> list[str]:
def get_monotonic(self) -> dict[str, str]:
def request_validation(self) -> None:
def show_validation_result(self, success: bool, message: str) -> None:
def open_schedule_builder(self) -> None:
def set_edit_mode(self, editing: bool) -> None:
def validate_timer_durations(self) -> tuple[bool, str]:
```

Private handlers manage presets, editor sizing, and monotonic
add, edit, remove, selection, and list refresh behavior.

---

## 5. Calendar Scheduling

### 5.1 Calendar Tab

The Calendar tab contains a preset selector, multiline `OnCalendar`
editor, Schedule Builder button, Validate Schedule button, and an
Upcoming Executions preview.

### 5.2 Calendar Expressions

`get_calendar()` returns nonblank lines from `calendar_edit`,
stripping surrounding whitespace from each line. Order is preserved;
manual duplicate lines are not removed.

### 5.3 Preset Selection

Selecting a preset adds its expression to the existing list if absent.
A duplicate triggers an informational dialog. After handling the
selection, the combo box returns to Custom Selection with signals
blocked during reset.

The preset values `quarterly` and `semiannually` are passed through
as literal expressions. The module does not independently validate
whether the installed systemd accepts them.

### 5.4 Schedule Builder

`open_schedule_builder()` launches `ScheduleBuilderDialog` and, if
accepted, obtains a shared schedule selection. It calls:

```python
new_expressions = schedule_to_oncalendar(selection)
```

`ValueError` and `IndexError` are displayed as Invalid Schedule warnings.
Converted expressions are appended only if not already present.

### 5.5 Calendar Validation Request

`request_validation()` displays the preview area. When no calendar
expressions exist, it shows `No calendar expressions specified.` and
does not emit a signal.

Otherwise, it displays `Validating schedule...` and emits:

```python
self.validationRequested.emit(expressions)
```

The panel does not perform calendar validation itself.

### 5.6 Validation Results

`show_validation_result()` writes the supplied message into the
read-only preview and shows the preview group. The `success` argument
is accepted but not otherwise interpreted by this method.

### 5.7 Calendar Editor Height

`_adjust_calendar_height()` uses a two-line minimum when empty,
a one-line minimum when populated, and an eight-line maximum.

---

## 6. Monotonic Scheduling

### 6.1 Trigger Selection

The Monotonic tab provides a trigger combo box, delay input,
Add/Update button, configured trigger list, and Edit/Remove buttons.

The combo box uses the keys in `MONOTONIC_FIELDS` and their corresponding
labels and tooltips.

### 6.2 Internal State

```python
self._monotonic_values: dict[str, str] = {}
self._editing_monotonic: str | None = None
```

The dictionary holds one value per trigger key. The editing key
tracks whether the current action is an update.

### 6.3 Adding a Trigger

`_add_monotonic_trigger()` requires a nonblank delay and a configured
`timespan_validator`. It invokes the validator and displays warnings
for unavailable validation, exceptions, or invalid values.

A trigger already present under the selected key cannot be added again
unless that key is the one currently being edited.

### 6.4 Editing a Trigger

Selecting Edit (or double-clicking a list item) loads the trigger key
and value into the controls, sets `_editing_monotonic`, changes the
button text to Update, and focuses the delay field.

If the trigger key is changed during editing, a successful update
removes the old key and stores the new key.

### 6.5 Removing a Trigger

Remove deletes the selected key from `_monotonic_values`.
If it was being edited, the editor resets the edit state and input.

### 6.6 Configured List

`_refresh_monotonic_list()` iterates `MONOTONIC_FIELDS` in fixed order,
showing configured keys as labeled items. The directive key is stored
in each item's `Qt.ItemDataRole.UserRole`.

Only keys present in `MONOTONIC_FIELDS` appear in the list. Other keys
already in `_monotonic_values` remain in the dictionary and can be
returned by `get_monotonic()` without appearing in the list.

### 6.7 Selection Controls

Edit and Remove are enabled only when a list item is selected.
The list has single-selection behavior and a fixed height calculated
for three rows.

---

## 7. Timer Options and Model Round Trip

### 7.1 Timer Options

| Control | Model field |
| --* | --* |
| Persistent checkbox | `persistent` |
| AccuracySec | `accuracy_sec` |
| RandomizedDelaySec | `randomized_delay_sec` |
| RandomizedOffsetSec | `randomized_offset_sec` |
| FixedRandomDelay | `fixed_random_delay` |
| OnClockChange | `on_clock_change` |
| OnTimezoneChange | `on_timezone_change` |
| WakeSystem | `wake_system` |
| RemainAfterElapse | `remain_after_elapse` |
| Unit | `unit` |

`RemainAfterElapse` offers Default (`None`), Yes (`True`), and No
(`False`). Blank text options are returned as `None`.

### 7.2 Loading an Existing Timer

`set_timer()` stores the timer and schedule descriptor, selects the
Calendar tab, populates all timer controls, copies the monotonic
mapping, resets the monotonic edit state, and refreshes the list.

### 7.3 Extracting an Existing Timer

When `_timer` exists, `get_timer()` uses `dataclasses.replace()` to
return an updated model with edited timer fields. Fields not explicitly
replaced, such as identity, runtime metadata, and unsupported directives,
remain on the replacement model.

### 7.4 Constructing a New Timer

When no timer was loaded, `get_timer()` creates a `SystemdTimerUnit`
with `name=""`, `fragment_path=Path()`, and `description=None`.
Identity is assigned by the enclosing `SystemdJobEditor`.

### 7.5 Independent Collections

`get_calendar()` returns a newly constructed list and
`get_monotonic()` returns a dictionary copy. The returned model does
not directly reuse the panel's `_monotonic_values` dictionary.

### 7.6 Schedule Descriptor Reference

`set_timer()` stores the supplied descriptor in `_schedule`, but
`get_timer()` does not update or return it. The enclosing editor
constructs its own schedule descriptor separately.

---

## 8. Validation and Implementation Considerations

### 8.1 Validator Contract

```python
timespan_validator: Callable[[str], tuple[bool, str]] | None
```

The caller must supply this validator. The panel does not initialize
a default implementation.

### 8.2 Duration Validation

`validate_timer_durations()` checks nonblank `AccuracySec`,
`RandomizedDelaySec`, and `RandomizedOffsetSec` values through the
injected validator. It returns `(False, message)` on failure or
`(True, "")` when all configured values pass.

If no validator is configured, it returns failure even when all
three duration fields are blank.

### 8.3 Monotonic Validation Timing

Monotonic delay validation occurs when adding or updating a trigger.
`validate_timer_durations()` does not revalidate the stored monotonic
mapping during dialog acceptance.

### 8.4 Calendar Validation Boundary

Calendar validation is asynchronous in the architectural sense that
it is delegated through a Qt signal. This panel does not guarantee
that validation has completed before its model is extracted.

### 8.5 Preset Validity

The `quarterly` and `semiannually` literal preset strings deserve
verification against actual systemd calendar syntax. The panel
currently appends them without translation.

### 8.6 Duplicate Handling

Preset and builder additions prevent exact duplicate expressions.
Manual calendar text can still contain duplicates. Monotonic triggers
are unique by directive key in the internal dictionary.

### 8.7 Scope and Identity

The panel does not assign the timer name or installation scope.
The enclosing editor currently targets user-level tasks.

### 8.8 Metadata Preservation

`replace()` retains unedited fields in an existing timer, but the
associated schedule descriptor is not round-tripped by this panel.
Future staging must preserve required comments, source paths, and
other metadata through the application-level workflow.

### 8.9 UI State

`set_edit_mode()` controls preview visibility, but validation requests
and results also explicitly show the preview. Callers should not
assume edit mode permanently controls preview visibility.

### 8.10 ChangeSet Integration

The future unified ChangeSet should track pending cron and systemd
changes. This panel should continue to return an in-memory timer
model without owning staging or installation.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Presenting timer configuration controls
* Editing calendar and monotonic schedules
* Editing timer options and activated unit selection
* Delegating calendar validation requests
* Validating configured duration inputs through a supplied callable
* Returning an updated or new timer model

### 9.2 Excluded Responsibilities

* Full calendar grammar validation
* systemd command execution
* Unit discovery and parsing
* Unit-file persistence
* Timer enablement and activation
* ChangeSet ownership
* Cron compatibility evaluation

### 9.3 Relationship to Other Components

The Models module defines timer and schedule structures.
`ScheduleBuilderDialog` supplies visual schedule selections.
`schedule_to_oncalendar()` converts those selections to calendar
expressions. `SystemdJobEditor` combines the returned timer with
its service model and desired state.

---

## 10. Architectural Invariants

### 10.1 Model-Only Editing

The panel shall not modify installed systemd units.

### 10.2 Stable Tab Order

The tabs shall remain Calendar, Monotonic, Options.

### 10.3 Multiple Calendar Expressions

The editor shall support multiple `OnCalendar` entries.

### 10.4 Calendar Ordering

Calendar extraction shall preserve the order of nonblank lines.

### 10.5 Exact Duplicate Prevention

Preset and builder additions shall not append exact duplicates.

### 10.6 External Calendar Validation

Calendar validation shall be requested through `validationRequested`.

### 10.7 Read-Only Preview

The upcoming-execution preview shall not be directly editable.

### 10.8 Explicit Monotonic Keys

Monotonic selection shall use the defined supported trigger keys.

### 10.9 Monotonic Key Uniqueness

The internal mapping shall contain at most one value per key.

### 10.10 Validated Monotonic Updates

Adding or updating a monotonic trigger shall require a successful
validation result from the configured timespan validator.

### 10.11 Edit and Remove Selection

Monotonic Edit and Remove shall require a selected list item.

### 10.12 Tri-State RemainAfterElapse

The editor shall preserve `None`, `True`, and `False` choices.

### 10.13 Existing Timer Preservation

Unedited timer fields shall remain preserved when using
`dataclasses.replace()` on an existing model.

### 10.14 New Timer Identity Delegation

The panel shall not invent a final name or fragment path for new timers.

### 10.15 Independent Collections

Calendar and monotonic extraction shall return independent collections.

### 10.16 Bounded Calendar Height

The calendar editor shall use bounded multiline height adjustment.

### 10.17 Unified ChangeSet Ownership

Pending changes shall be managed by one application-level ChangeSet,
not by this editor panel.

### 10.18 No Implicit Installation

Model extraction and validation shall not install or activate timers.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* SystemdEditor.md
* ServiceEditorPanel.md
* ScheduleConverter.md
* Builder.md
* Parsers.md

Additional related documents should be linked as corresponding
modules are documented.

---