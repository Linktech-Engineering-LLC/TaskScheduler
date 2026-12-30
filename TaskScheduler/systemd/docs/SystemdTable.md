# Systemd Table Widget

**Title:** Systemd Table Widget  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools, TaskScheduler UI helpers  
**Source:** `TaskScheduler/systemd/systemd_table.py`  
**Version:** Not specified in source  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Core Components](#4-core-components)
5. [Table Configuration](#5-table-configuration)
6. [Population Workflow](#6-population-workflow)
7. [Selection Handling](#7-selection-handling)
8. [Implementation Considerations](#8-implementation-considerations)
9. [Architectural Boundaries](#9-architectural-boundaries)
10. [Architectural Invariants](#10-architectural-invariants)
11. [Documentation](#11-documentation)

---

## 1. Overview

The Systemd Table Widget presents discovered systemd tasks in a
configuration-driven Qt table. It displays timer and service names,
service descriptions, and simplified enabled and active states.

`SystemdTableWidget` extends `QTableWidget` and `QtLoggerMixin`.
The widget provides table initialization, task display, and selected-row
retrieval. It does not discover, edit, stage, validate, or install tasks.

---

## 2. Purpose

The module provides a consistent presentation surface for systemd tasks.

Its responsibilities include:

* Initializing a Qt table from application configuration
* Using configured column names and status labels
* Populating rows from task model properties
* Displaying missing or unrecognized columns as empty cells
* Reporting the first selected row index
* Logging table initialization

The table remains a view over task information, not the authoritative
owner of task models or pending changes.

---

## 3. Architecture

### 3.1 Data Flow

The widget receives an application configuration during construction.
`table.apply_table_structure()` applies the configured structure.
Later, `populate(tasks)` reads the systemd feature settings, maps task
fields to display strings, and writes cells into the Qt table.

A caller can query `selected_row()` to identify a selected display row.

### 3.2 Dependencies

| Dependency | Purpose |
| --* | --* |
| `QTableWidget` | Table display and selection |
| `QTableWidgetItem` | Individual display cells |
| `QtLoggerMixin` | Logging integration |
| `PROJECTNAME` | Logger project identity |
| `..helpers.table` | Configured table structure |
| Task objects | Provide timer, service, enabled, and active properties |

### 3.3 Design Principle

The table renders data supplied by its caller. It does not determine
which tasks exist or whether displayed tasks have pending modifications.

---

## 4. Core Components

### 4.1 Component Summary

| Component | Responsibility |
| --* | --* |
| `SystemdTableWidget` | Configured systemd task table |
| `__init__()` | Logger and table initialization |
| `populate()` | Renders task rows |
| `selected_row()` | Returns the first selected row or `-1` |

### 4.2 SystemdTableWidget

```python
class SystemdTableWidget(QTableWidget, QtLoggerMixin):
```

The class combines standard Qt table behavior with application logging.

### 4.3 Constructor

```python
def __init__(
    self,
    config: dict | None = None,
    logctx: dict | None = None,
):
```

The constructor initializes logging with context, component `SYSTEMD`,
and `PROJECTNAME`. It stores `config or {}` and applies the systemd
table structure using the shared table helper.

It then logs:

```text
SystemdTableWidget Structure Initialized.
```

### 4.4 populate()

```python
def populate(self, tasks):
```

Reads column and label configuration, sets the row count to the number
of tasks, and writes a `QTableWidgetItem` for each configured column.

### 4.5 selected_row()

```python
def selected_row(self) -> int:
```

Returns the first row from `selectionModel().selectedRows()`.
Returns `-1` when no row is selected.

---

## 5. Table Configuration

### 5.1 Configuration Location

Both initialization and population retrieve settings from:

```python
self.config.get("features", {}).get("systemd", {})
```

The widget does not read configuration files directly.

### 5.2 Table Structure

The constructor delegates table structure to:

```python
table.apply_table_structure(self, systemd_cfg)
```

Column count, headers, and other structural behavior depend on the
shared helper and supplied configuration.

### 5.3 Column Configuration

`populate()` obtains columns using:

```python
columns = systemd_cfg.get("columns", [])
```

The displayed column order follows this list. Unrecognized names
produce empty text rather than an exception.

### 5.4 Status Labels

The default label mapping is:

```python
{
    "active": "active",
    "inactive": "inactive",
    "enabled": "enabled",
    "disabled": "disabled",
}
```

The entire default mapping is used only when `status_labels` is absent.
If a custom mapping is supplied but omits one of these keys,
`populate()` may raise `KeyError`.

---

## 6. Population Workflow

### 6.1 Row Count

The table sets its row count using:

```python
self.setRowCount(len(tasks))
```

The input must support `len()` and iteration. No explicit type
annotation or validation is supplied.

### 6.2 Task Field Mapping

For each task, the widget builds these values:

| Column | Value source |
| --* | --* |
| `Timer` | `task.timer.name` |
| `Service` | `task.service.name` |
| `Description` | `task.service.description or ""` |
| `Enabled` | Configured enabled/disabled label based on `task.enabled` |
| `Active` | Configured active/inactive label based on `task.active` |

### 6.3 Cell Construction

Each configured column is looked up in the values mapping and
converted to text:

```python
QTableWidgetItem(str(values.get(column_name, "")))
```

The item is placed using `setItem(row, col, item)`.

### 6.4 Empty Inputs

An empty task collection sets the row count to zero.
An empty configured column list results in no populated cells.

### 6.5 Presentation Semantics

The widget uses the task model's derived `enabled` and `active`
properties. It does not query systemd directly to verify those states.

---

## 7. Selection Handling

### 7.1 Selected Row

The selection method reads:

```python
indexes = self.selectionModel().selectedRows()
```

If there are selected rows, the method returns the first row number.

### 7.2 No Selection

When no rows are selected, the method returns:

```python
-1
```

### 7.3 Row Identity

The returned integer is a current display-row index, not a persistent
task identifier. If sorting, filtering, or repopulation changes row
order, callers must not treat the index as a stable task identity.

---

## 8. Implementation Considerations

### 8.1 Task Input Contract

The method expects objects exposing `timer.name`, `service.name`,
`service.description`, `enabled`, and `active`. The source does not
annotate `tasks` or verify these attributes.

### 8.2 Configuration Consistency

`apply_table_structure()` and `populate()` both use the systemd feature
configuration. The helper's column setup must be consistent with the
`columns` list consumed during population.

### 8.3 Partial Label Mappings

A partial custom `status_labels` dictionary can cause `KeyError`.
The implementation does not merge custom labels with defaults.

### 8.4 State Interpretation

`SystemdTask.active` currently depends on the model's `load_state`
comparison. That may not reflect actual systemd `ActiveState`.
The table merely displays the provided property.

### 8.5 Sorting and Selection

The table does not store task IDs in item data or maintain a row-to-task
mapping. A future ChangeSet integration must use stable task identity,
not the current display-row number.

### 8.6 Read-Only Role

The widget populates display cells but does not enforce a separate
read-only edit policy in this module. Whether users can edit cells
interactively depends on the shared table helper or surrounding UI.

### 8.7 Logging

Only structural initialization is logged here. Population and selection
do not produce additional log messages.

### 8.8 Unified ChangeSet Integration

The planned unified ChangeSet should remain owned by the application
layer. A future view may display staged state, but this widget should
not become responsible for change consolidation or installation.

---

## 9. Architectural Boundaries

### 9.1 Responsibilities

* Displaying supplied systemd task information
* Applying configured column and status-label presentation
* Providing selected display-row information
* Logging structural initialization

### 9.2 Excluded Responsibilities

* Task discovery and loading
* Task model creation or mutation
* Directive validation
* ChangeSet management
* Unit-file persistence
* systemd lifecycle operations
* Cron conversion

### 9.3 Relationship to Other Components

The shared table helper establishes the table structure. Task models
provide display values. Higher-level UI orchestration supplies tasks,
handles selection, and will eventually map task identities to the
unified ChangeSet.

---

## 10. Architectural Invariants

### 10.1 Presentation Boundary

The table shall not directly install or modify systemd units.

### 10.2 Caller-Owned Tasks

Task collections shall be supplied by a caller rather than discovered
inside the widget.

### 10.3 Configured Structure

Table structure shall be delegated to the shared table helper.

### 10.4 Configured Column Order

Displayed columns shall follow the supplied column configuration.

### 10.5 Known Field Mapping

Supported columns shall map to the defined task properties.

### 10.6 Unknown Column Fallback

Unrecognized column names shall display empty text.

### 10.7 Description Fallback

A missing or false-valued description shall display as empty text.

### 10.8 Configured Status Labels

Enabled and active values shall use the selected label mapping.

### 10.9 No Runtime State Inference

The widget shall not independently infer actual systemd state.

### 10.10 Row Count Consistency

The displayed row count shall match the supplied task collection length.

### 10.11 String Cell Values

Cell contents shall be converted to strings for presentation.

### 10.12 No Selection Sentinel

`selected_row()` shall return `-1` when no row is selected.

### 10.13 First Selected Row

When selection exists, the method shall return the first selected row.

### 10.14 Display Index Separation

A row index shall not be treated as a stable task identity.

### 10.15 No Implicit Model Mutation

Population shall not intentionally modify supplied task models.

### 10.16 Application-Level ChangeSet

Pending cron and systemd changes shall belong to one application-level
ChangeSet, not to the table widget.

### 10.17 No Implicit Persistence

Population or selection shall not save or apply task changes.

### 10.18 Validation Separation

A displayed row shall not imply a valid or installable configuration.

---

## 11. Documentation

### 11.1 Navigation

* ../README.md
* ../../README.md

### 11.2 Related Documents

* SystemdEditor.md
* ServiceEditorPanel.md
* Models.md
* Discovery.md

Additional related documentation should be linked as corresponding
modules are documented.

---