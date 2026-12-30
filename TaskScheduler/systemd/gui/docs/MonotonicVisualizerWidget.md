# Monotonic Visualizer Widget

**Title:** Monotonic Visualizer Widget  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6  
**Source:** `TaskScheduler/systemd/gui/monotonic_visualizer_widget.py`  
**Version:** 1.0.0  
**Status:** Active Development  
**Last Updated:** 2026-12-30

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Display Behavior](#5-display-behavior)
6. [Initialization Workflow](#6-initialization-workflow)
7. [Usage](#7-usage)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Monotonic Visualizer Widget is a small PySide6 presentation component
for displaying the monotonic trigger values associated with a systemd timer.

It accepts a dictionary of directive names and their configured values,
then creates one label per entry. If no entries are supplied, it displays
an em dash as an empty-state indicator.

The widget does not interpret, validate, edit, or execute schedules.

---

## 2. Purpose

The module provides a compact, read-only visual representation of
monotonic scheduling configuration.

Its responsibilities include:

* Accepting a mapping of monotonic directive names to values
* Displaying each mapping entry in a separate label
* Emphasizing directive names through bold formatting
* Displaying a consistent placeholder when no triggers exist
* Using a compact vertical layout

It does not calculate the next execution time or evaluate timer semantics.

---

## 3. Architecture

### 3.1 Presentation Flow

The caller supplies a `dict[str, str]` to the constructor.
The widget creates a `QVBoxLayout`, then chooses either an empty-state
label or a sequence of labels constructed from the supplied entries.

No separate model, controller, signal, or background process is used.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `QWidget` | Base visual component |
| `QVBoxLayout` | Vertically arranges labels |
| `QLabel` | Displays directive names and values |

### 3.3 Design Principle

The widget presents supplied data without taking ownership of the
underlying timer configuration or performing scheduling operations.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `MonotonicVisualizerWidget` | Renders monotonic trigger entries |
| `__init__()` | Creates the layout and labels |

### 4.2 MonotonicVisualizerWidget

```python
class MonotonicVisualizerWidget(QWidget):
    def __init__(self, monotonic: dict[str, str], parent=None):
        ...
```

The constructor accepts:

| Parameter | Type | Purpose |
| --* | --* | --* |
| `monotonic` | `dict[str, str]` | Directive names mapped to configured values |
| `parent` | Optional QWidget parent | Qt widget ownership |

The mapping is read during construction. It is not retained as an
instance attribute.

---

## 5. Display Behavior

### 5.1 Empty Configuration

When the mapping is empty, the widget adds one label containing:

```text
—
```

The constructor then returns without creating trigger labels.

### 5.2 Configured Triggers

For each entry, the widget creates:

```python
QLabel(f"<b>{key}</b>: {value}")
```

For example, a mapping containing `OnBootSec: 5min` is displayed with
`OnBootSec` emphasized and `5min` following it.

### 5.3 Entry Ordering

Entries appear in dictionary iteration order. The widget does not
sort or normalize the supplied keys.

### 5.4 Layout Margins

The vertical layout uses:

```python
layout.setContentsMargins(2, 2, 2, 2)
```

This provides a compact presentation suitable for embedding in
another interface.

---

## 6. Initialization Workflow

The constructor:

1. Initializes the `QWidget` base class.
2. Creates a `QVBoxLayout` attached to the widget.
3. Sets margins to two pixels on all sides.
4. Checks whether the supplied dictionary is empty.
5. Adds the empty-state label if no entries exist.
6. Otherwise iterates through the dictionary.
7. Creates and adds one `QLabel` per entry.

No further update or refresh method is defined.

---

## 7. Usage

### 7.1 Example

```python
widget = MonotonicVisualizerWidget({
    "OnBootSec": "5min",
    "OnUnitActiveSec": "1h",
})
```

The resulting widget displays two labels in the supplied order.

### 7.2 Empty Example

```python
widget = MonotonicVisualizerWidget({})
```

The widget displays the empty-state indicator.

### 7.3 Refresh Behavior

The implementation renders its content only during construction.
To display a different mapping, a caller must currently create a new
widget or manage the existing child labels externally.

---

## 8. Implementation Considerations

### 8.1 Presentation Only

The widget does not validate systemd directive names or timespan values.
A displayed entry is not evidence of a valid timer configuration.

### 8.2 HTML Interpretation

`QLabel` may interpret the supplied string as rich text because the
label contains `<b>` markup. The code interpolates directive keys and
values without HTML escaping. Untrusted text may therefore affect
rendering and should be escaped before use in a rich-text context.

### 8.3 No Reactive Updates

The widget does not retain the mapping, listen for model changes,
or expose a `set_monotonic()` method.

### 8.4 No Canonical Ordering

Dictionary insertion order controls display order. The widget does
not use `MONOTONIC_FIELDS` or another canonical directive order.

### 8.5 No Explicit Empty-Value Handling

A nonempty dictionary containing empty strings still creates labels.
Only an empty dictionary triggers the em dash placeholder.

### 8.6 ChangeSet Integration

The future unified ChangeSet may supply proposed or installed timer
models to a higher-level view. This widget should remain a presentation
component rather than owning staged changes.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Rendering supplied monotonic entries
* Providing a compact empty-state indicator
* Formatting directive labels for readability

### 9.2 Excluded Responsibilities

* Timer discovery and loading
* Calendar or monotonic parsing
* Duration validation
* Task editing
* ChangeSet management
* Unit persistence and installation
* Runtime scheduling calculations

### 9.3 Relationship to Other Components

A caller supplies the monotonic dictionary, potentially from a
`SystemdTimerUnit` model. The widget does not import the model or
require the systemd service manager.

---

## 10. Architectural Invariants

### 10.1 Read-Only Presentation

The widget shall not modify systemd configuration or runtime state.

### 10.2 Explicit Input Mapping

The constructor shall consume a mapping of directive names to values.

### 10.3 Empty-State Representation

An empty mapping shall produce a visible placeholder.

### 10.4 One Label Per Entry

Each supplied entry shall produce one trigger label.

### 10.5 Directive Name Emphasis

The directive name shall be visually distinguished from its value.

### 10.6 Input Ordering

The display shall follow the iteration order of the supplied mapping.

### 10.7 No Implicit Validation

Rendering an entry shall not establish directive or duration validity.

### 10.8 No Implicit Normalization

The widget shall not alter the supplied directive names or values.

### 10.9 Compact Layout

The widget shall retain a compact vertical arrangement.

### 10.10 No Systemd Dependency

Widget construction shall not execute systemd commands.

### 10.11 No Persistent State

The widget shall not store timer configuration outside its presentation.

### 10.12 No Model Ownership

The widget shall not become the authoritative owner of timer data.

### 10.13 No Implicit Editing

The component shall not expose configuration editing behavior.

### 10.14 No Automatic Refresh

Construction shall not imply ongoing synchronization with a timer model.

### 10.15 Safe Rich-Text Presentation

Future changes should escape untrusted directive text before rich-text
rendering to prevent unintended markup interpretation.

### 10.16 No Scheduling Computation

The widget shall not calculate execution times.

### 10.17 ChangeSet Separation

Pending changes shall remain owned by the application-level ChangeSet.

### 10.18 No Implicit Persistence

Displaying a trigger shall not save or install any configuration.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* Models.md
* TimerEditorPanel.md
* SystemdEditor.md
* Parsers.md

Related document paths should be adjusted to match the repository's
final documentation directory layout.

---