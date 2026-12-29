# Systemd GUI

**Title:** Systemd GUI Components  
**Suite:** TaskScheduler  
**Maintainer:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd, PySide6  
**Status:** Active Development  
**Last Updated:** 2026-12-29

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Package Structure](#4-package-structure)
5. [GUI Components](#5-gui-components)
6. [Architectural Boundaries](#6-architectural-boundaries)
7. [Implementation Status](#7-implementation-status)
8. [Documentation](#8-documentation)

---

## 1. Overview

The Systemd GUI package provides graphical components for presenting,
visualizing, and interacting with systemd services and timers within
TaskScheduler.

The package supports systemd task presentation, service parameter editing,
and graphical interpretation of calendar and monotonic timer schedules.

GUI components operate on structured Systemd application models and
delegate system-level operations to the appropriate subsystem components.

Detailed component documentation is maintained in the `docs/` directory.

---

## 2. Purpose

The Systemd GUI package provides the presentation layer for systemd
functionality within TaskScheduler.

Its primary responsibilities include:

* Presenting discovered systemd services and timers
* Providing task selection and interaction workflows
* Supporting service parameter configuration
* Visualizing calendar-based timer schedules
* Visualizing monotonic timer schedules
* Presenting configuration information
* Providing user feedback during configuration workflows

The package separates graphical presentation from systemd discovery,
parsing, model construction, and operating system interaction.

---

## 3. Architecture

The Systemd GUI package forms the presentation layer of the Systemd
subsystem.

Its components interact with the application's structured models
and supporting services rather than directly implementing systemd
configuration parsing or resource discovery.

The GUI architecture emphasizes:

* Separation of presentation and system operations
* Reuse of structured Systemd models
* Independent visualization components
* Consistent interaction patterns
* Delegation of configuration validation
* Preservation of existing configuration information

The package contains components responsible for task presentation,
parameter editing, and schedule visualization.

Detailed architectural relationships are documented separately.

---

## 4. Package Structure

The current package organization is:

```text
gui/
├── docs/
│
├── __init__.py
├── monotonic_visualizer_widget.py
├── service_parameter_editor.py
├── systemd_tasks_window.py
├── visualizer_widget.py
│
└── README.md
```

Python-generated cache directories are excluded.

### Directory Responsibilities

| Directory | Responsibility |
|---|---|
| `docs/` | Detailed GUI component and architecture documentation |

The package README serves as the navigation entry point for
Systemd GUI documentation.

---

## 5. GUI Components

The Systemd GUI package contains the following modules.

| Module | Responsibility |
|---|---|
| `__init__.py` | GUI package initialization |
| `monotonic_visualizer_widget.py` | Graphical visualization of monotonic timer schedules |
| `service_parameter_editor.py` | Interface for editing systemd service parameters |
| `systemd_tasks_window.py` | Presentation and interaction with systemd tasks |
| `visualizer_widget.py` | Graphical visualization of calendar-based timer schedules |

### Component Organization

The components are organized around three primary responsibilities.

#### Task Presentation

`systemd_tasks_window.py`

Provides the graphical interface for displaying and interacting
with systemd tasks.

#### Configuration Editing

`service_parameter_editor.py`

Provides graphical controls for managing systemd service parameters.

#### Schedule Visualization

`visualizer_widget.py`  
`monotonic_visualizer_widget.py`

Provide graphical representations of systemd timer schedules.

Calendar and monotonic schedule visualization remain separate
components because their scheduling semantics differ.

Detailed implementation information belongs in the corresponding
component documentation.

---

## 6. Architectural Boundaries

The Systemd GUI package is responsible for:

* Graphical presentation of systemd resources
* User interaction and input collection
* Configuration editing controls
* Schedule visualization
* Displaying validation results
* Communicating user actions to supporting application components

The package is not responsible for:

* Discovering systemd units
* Parsing native unit files
* Directly executing systemctl operations
* Installing or enabling systemd units
* Persisting systemd configuration
* Managing application sessions
* Main application orchestration

These responsibilities belong to the appropriate Systemd subsystem
or higher application layers.

GUI components should consume and update structured application
models through defined interfaces rather than maintaining competing
configuration representations.

---

## 7. Implementation Status

The Systemd GUI package is under active development.

### Established Functionality

* Systemd task presentation
* Calendar schedule visualization
* Monotonic schedule visualization
* Service parameter editing interface

### Current Development

Ongoing development focuses on:

* Integration with the Systemd configuration editor
* Configuration validation feedback
* Consistent handling of service parameters
* Synchronization between GUI controls and structured models
* Preservation of existing configuration information

### Future Development

Planned enhancements include:

* Expanded configuration editing workflows
* Integration with configuration persistence
* Integration with systemd lifecycle operations
* Scope-dependent configuration controls
* System-level management support
* Remote systemd management interfaces

Implementation status should be updated as capabilities are completed
and validated.

---

## 8. Documentation

Detailed GUI documentation is maintained in the `docs/` directory.

This README serves as the primary navigation entry point for the
Systemd GUI package.

### 8.1 Navigation

| Location | Description |
|---|---|
| [Systemd README](../README.md) | Parent Systemd subsystem overview |
| [Systemd Documentation](../docs/) | Core Systemd architecture and implementation documentation |
| [GUI Documentation](docs/) | Detailed Systemd GUI component documentation |
| [TaskScheduler README](../../../README.md) | Parent TaskScheduler documentation |

### 8.2 Related Documents

The following documentation subjects belong within `gui/docs/`:

* Systemd GUI architecture
* Systemd task window
* Service parameter editor
* Calendar schedule visualizer
* Monotonic schedule visualizer
* GUI interaction workflows
* Configuration validation and feedback

Individual documents should describe component responsibilities,
interfaces, dependencies, and relevant architectural constraints.

Documentation must distinguish implemented behavior from planned
functionality.

---
