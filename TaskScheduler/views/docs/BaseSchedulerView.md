# BaseSchedulerView

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6  
**Last Updated:** 2026-12-08

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [User Interface Layout](#4-user-interface-layout)
5. [Signal Model](#5-signal-model)
6. [Extension Model](#6-extension-model)
7. [Dirty State Management](#7-dirty-state-management)
8. [Invariants](#8-invariants)
9. [Workflow Examples](#9-workflow-examples)
10. [Documentation](#10-documentation)

---

## 1. Overview

BaseSchedulerView provides the common scheduler user interface infrastructure used throughout TaskScheduler.

It defines the shared layout, actions, signals, and workflow behavior used by scheduler implementations.

Concrete scheduler implementations derive from BaseSchedulerView and provide scheduler-specific widgets and behaviors.

Examples include:

* CronView
* SystemdView

BaseSchedulerView serves as the architectural foundation for scheduler user interfaces.

---

## 2. Purpose

The purpose of BaseSchedulerView is to eliminate duplicated scheduler user interface construction.

Responsibilities include:

* Shared scheduler layout
* Shared action buttons
* Shared workflow signals
* Shared dirty-state handling
* Scheduler view consistency
* Scheduler extensibility

BaseSchedulerView does not provide scheduler-specific business logic.

---

## 3. Architecture

BaseSchedulerView serves as the root of the scheduler view hierarchy.

```text
BaseSchedulerView
├── CronView
└── SystemdView
```

The architecture separates:

```text
Presentation Framework
        ↓
BaseSchedulerView
        ↓
Concrete Scheduler View
        ↓
User Interaction
```

Scheduler-specific implementations provide the functionality required by the base infrastructure.

---

## 4. User Interface Layout

All scheduler views share a common layout.

```text
Scheduler Section
        ↓
Scheduled Tasks
        ↓
Actions
```

### Scheduler Section

Provided by derived classes.

Examples:

* Environment Variables
* Systemd Configuration

### Scheduled Tasks

Contains:

* Task Table
* Add
* Edit
* Delete
* Run
* Toggle

### Actions

Contains:

* Transfer
* Save
* Reload
* Previous

The actions section remains consistent across scheduler implementations.

---

## 5. Signal Model

BaseSchedulerView provides shared signals.

### Dirty State

```python
dirtyChanged
```

### Workflow Signals

```python
saveRequested
reloadRequested
transferRequested
previousRequested
runRequested
```

Signals are emitted by views and handled by higher-level application components.

---

## 6. Extension Model

Derived views implement scheduler-specific functionality.

### Required Methods

```python
scheduler_group_title()
```

```python
create_scheduler_widget()
```

```python
create_scheduler_buttons()
```

```python
create_task_table()
```

```python
update_task_buttons()
```

These methods allow scheduler implementations to customize behavior while preserving the shared user experience.

---

## 7. Dirty State Management

BaseSchedulerView manages common dirty-state behavior.

Dirty state is controlled through:

```python
set_dirty()
```

Responsibilities include:

* State tracking
* Save button state
* dirtyChanged emission

Derived views should mark themselves dirty when scheduler data changes.

### Dirty Workflow

```text
User Modification
        ↓
set_dirty(True)
        ↓
dirtyChanged
        ↓
Save Enabled
```

---

## 8. Invariants

The following invariants apply to all scheduler views.

### Shared Layout

All scheduler views shall inherit from BaseSchedulerView.

### Shared Actions

All scheduler views shall provide:

* Save
* Reload
* Previous
* Run

### Separation of Concerns

BaseSchedulerView shall not implement scheduler-specific business logic.

### Signal-Based Workflows

Scheduler actions shall be communicated through signals.

### Consistent User Experience

Scheduler views shall present a consistent interaction model.

---

## 9. Workflow Examples

### Scheduler View Creation

```text
MainWindow
    ↓
BaseSchedulerView
    ↓
Derived View
```

### Save Workflow

```text
Save
    ↓
saveRequested
    ↓
MainWindow
    ↓
Manager
```

### Reload Workflow

```text
Reload
    ↓
reloadRequested
    ↓
MainWindow
    ↓
Manager
```

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [CronView.md](CronView.md)
* [SystemdView.md](SystemdView.md)