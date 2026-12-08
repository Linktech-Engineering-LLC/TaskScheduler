# SystemdView

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, SystemdTask, SystemdManager, BaseSchedulerView  
**Last Updated:** 2026-12-08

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
9. [Implementation Notes](#9-implementation-notes)
10. [Documentation](#10-documentation)

---

## 1. Overview

SystemdView serves as the primary user interface for Systemd scheduler management within TaskScheduler.

The view is responsible for presenting timers, services, schedules, and related task information while delegating execution and persistence operations to higher-level application components.

SystemdView derives from BaseSchedulerView and participates in the shared scheduler view architecture.

Business logic is intentionally owned by MainWindow and SystemdManager.

---

## 2. Purpose

The purpose of SystemdView is to provide a unified interface for working with Systemd timer and service resources.

Responsibilities include:

* Displaying Systemd tasks
* Managing user selections
* Tracking modification state
* Emitting workflow signals
* Coordinating scheduler-specific editors

The view shall not directly execute systemctl operations.

---

## 3. Architecture

SystemdView is built upon BaseSchedulerView.

```text
BaseSchedulerView
        │
        ▼
    SystemdView
```

The resulting user interface follows the shared scheduler layout.

```text
SystemdView
├── Systemd Configuration
│
├── Scheduled Tasks
│   └── SystemdTableWidget
│
└── Actions
    ├── Transfer
    ├── Save
    ├── Reload
    ├── Previous
    └── Run
```

SystemdView operates between the presentation layer and the orchestration layer.

```text
SystemdManager
       ↓
MainWindow
       ↓
SystemdView
       ↓
User Interaction
```

---

## 4. User Interface Layout

### Systemd Configuration

The scheduler-specific section contains Systemd-related configuration and management controls.

The exact contents may evolve as additional Systemd functionality is implemented.

### Scheduled Tasks

The Scheduled Tasks section contains:

* SystemdTableWidget
* Add
* Edit
* Delete
* Toggle
* Run

Scheduled tasks are represented by SystemdTask objects.

### Actions

The Actions section is inherited from BaseSchedulerView.

Available actions include:

* Transfer
* Save
* Reload
* Previous

These actions initiate higher-level workflows through signals.

---

## 5. Signal Model

SystemdView uses the shared BaseSchedulerView signal model.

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

The view emits requests rather than performing operations directly.

---

## 6. Data Management

The view maintains collections representing the current editable scheduler state.

Primary data objects include:

```python
SystemdTask
```

A SystemdTask represents:

* SystemdTimerUnit
* SystemdServiceUnit
* SystemdScheduleDescriptor

The view refreshes its display through populate-style workflows as scheduler data changes.

---

## 7. Dirty State Management

Dirty-state management is inherited from BaseSchedulerView.

State updates are coordinated through:

```python
set_dirty()
```

Responsibilities include:

* State tracking
* Save button state
* dirtyChanged emission

---

## 8. Invariants

### Scheduler Architecture

SystemdView shall inherit from BaseSchedulerView.

### Separation of Concerns

SystemdView shall not execute scheduler operations directly.

SystemdManager is responsible for interacting with Systemd.

### Data Integrity

Displayed scheduler data shall remain synchronized with the active SystemdTask collection.

### Signal-Based Workflows

Scheduler actions shall be communicated using signals.

---

## 9. Implementation Notes

SystemdView is currently under active development.

The architecture is intended to leverage strongly typed Systemd models including:

* SystemdTask
* SystemdTimerUnit
* SystemdServiceUnit
* SystemdScheduleDescriptor

Dictionary-based scheduler representations should be replaced by model-based representations whenever practical.

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [BaseSchedulerView.md](BaseSchedulerView.md)
* [CronView.md](CronView.md)
* SystemdTask.md
* SystemdManager.md
