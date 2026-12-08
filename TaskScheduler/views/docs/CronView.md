# CronView

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, CronEntry, CronJobEditor, CronTableWidget, EnvironmentVariable  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [User Interface Layout](#4-user-interface-layout)
5. [Signal Model](#5-signal-model)
6. [Data Management](#6-data-management)
7. [Dirty State Management](#7-dirty-state-management)
8. [Invariants](#8-invariants)
9. [Workflow Examples](#9-workflow-examples)
10. [Documentation](#10-documentation)

---

## 1. Overview

The CronView serves as the primary user interface for cron management within TaskScheduler.

It combines environment variable management, scheduled task management, and user actions into a single composite view.

The view is responsible for presentation and user interaction while delegating installation, archive management, execution, and persistence operations to higher-level application components.

Business logic is intentionally owned by MainWindow and CronManager.

---

## 2. Purpose

The purpose of CronView is to provide a unified interface for working with cron-related resources.

Responsibilities include:

* Displaying scheduled tasks
* Displaying environment variables
* Editing scheduled tasks
* Editing environment variables
* Managing user selections
* Tracking modification state
* Emitting workflow signals

The view shall not directly install crontabs or execute system commands.

---

## 3. Architecture

CronView acts as a composite view.

```text
CronView
├── Environment Variables
│   └── EnvironmentTableWidget
│
├── Scheduled Tasks
│   └── CronTableWidget
│
└── Actions
    ├── Transfer
    ├── Save
    ├── Reload
    ├── Previous
    └── Run
```

The view operates between the presentation layer and the orchestration layer.

```text
CronManager
    ↓
MainWindow
    ↓
CronView
    ↓
User Interaction
```

---

## 4. User Interface Layout

### Environment Variables

The Environment Variables section contains:

* EnvironmentTableWidget
* Add
* Edit
* Delete
* Toggle

Environment variables may be edited independently of scheduled tasks.

### Scheduled Tasks

The Scheduled Tasks section contains:

* CronTableWidget
* Add
* Edit
* Delete
* Toggle
* Run

Scheduled tasks are represented by CronEntry objects.

### Actions

The Actions section contains:

* Transfer
* Save
* Reload
* Previous

These actions initiate higher-level workflows through signals.

---

## 5. Signal Model

CronView uses signals to communicate with MainWindow.

### Data Signals

```python
cronChanged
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

The view emits requests rather than performing operations directly.

This architecture maintains separation between presentation and business logic.

### Example

```text
Previous Button
    ↓
previousRequested
    ↓
MainWindow
    ↓
CronManager
```

---

## 6. Data Management

The view internally maintains:

```python
self.cron_rows
self.environment_rows
```

These collections represent the editable state of the current configuration.

### Population

Data is loaded through:

```python
populate()
```

Responsibilities include:

* Updating internal data
* Refreshing both tables
* Resizing environment controls
* Preserving dirty state

### Selection Coordination

Only one table may have an active selection.

If an environment variable is selected:

```text
Task Selection Cleared
```

If a scheduled task is selected:

```text
Environment Selection Cleared
```

This prevents conflicting actions.

---

## 7. Dirty State Management

CronView tracks modification state using:

```python
self.cron_dirty
```

The state is managed through:

```python
set_dirty()
```

When modifications occur:

* New task
* Edit task
* Delete task
* Toggle task
* New variable
* Edit variable
* Delete variable
* Toggle variable

the dirty flag is set.

### Save Button Behavior

The Save button remains disabled when:

```python
cron_dirty == False
```

The Save button is enabled when:

```python
cron_dirty == True
```

### Dirty Workflow

```text
User Edit
    ↓
set_dirty(True)
    ↓
dirtyChanged
    ↓
Save Enabled
```

---

## 8. Invariants

The followingon changes shall update button states.

### Dirty State

* Any modification shall mark the view dirty.
* Dirty state shall enable Save.
* Dirty state shall emit dirtyChanged.

### Separation of Concerns

* CronView shall not install crontabs.
* CronView shall not manage archives.
* CronView shall not execute shell commands.
* CronView shall emit requests rather than perform operations.

### Data Integrity

* cron_rows shall remain synchronized with CronTableWidget.
* environment_rows shall remain synchronized with EnvironmentTableWidget.

---

## 9. Workflow Examples

### Create Scheduled Task

```text
Add Task
    ↓
CronJobEditor
    ↓
CronEntry
    ↓
cron_rows
    ↓
populate()
    ↓
set_dirty(True)
```

### Load Previous Crontab

```text
Previous
    ↓
previousRequested
    ↓
MainWindow
    ↓
ArchiveBrowserDialog
    ↓
CronManager
    ↓
populate()
    ↓
set_dirty(True)
```

### Execute Task

```text
Select Task
    ↓
Run
    ↓
runRequested
    ↓
MainWindow
    ↓
CronManager
```

### Save Changes

```text
Save
    ↓
saveRequested
    ↓
MainWindow
    ↓
CronManager
```

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [CronEntry.md](CronEntry.md)
* [CronJobEditor.md](CronJobEditor.md)
* [CronTableWidget.md](CronTableWidget.md)
* [CronManager.md](../../logic/docs/CronManager.md)
* ExecutionScope.md
* EnvironmentVariable.md