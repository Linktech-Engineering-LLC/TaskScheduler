# Systemd

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, systemd  
**Last Updated:** 2026-12-08

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Package Structure](#4-package-structure)
5. [Core Components](#5-core-components)
6. [GUI Components](#6-gui-components)
7. [Data Models](#7-data-models)
8. [Architectural Boundaries](#8-architectural-boundaries)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Implementation Notes](#10-implementation-notes)
11. [Documentation](#11-documentation)

---

## 1. Overview

The systemd package provides Systemd timer discovery, loading, parsing, visualization, and user interface support for TaskScheduler.

The package converts native Systemd configuration into strongly typed TaskScheduler models suitable for presentation, management, and future editing operations.

Systemd support is implemented independently from cron support while maintaining a consistent scheduler user experience.

---

## 2. Purpose

The purpose of the systemd package is to provide:

* Timer discovery
* Service discovery
* Unit loading
* Schedule interpretation
* Schedule visualization
* Strongly typed scheduler models
* User interface integration

The package serves as the primary Systemd integration layer for TaskScheduler.

---

## 3. Architecture

The Systemd subsystem operates between operating system resources and user interface components.

```text
systemd
    ↓
Discovery
    ↓
Loader
    ↓
Builder
    ↓
Models
    ↓
SystemdManager
    ↓
SystemdView
```

The package is responsible for converting Systemd resources into reusable application models.

---

## 4. Package Structure

```text
systemd
├── gui
│   ├── monotonic_visualizer_widget.py
│   ├── systemd_tasks_window.py
│   └── visualizer_widget.py
│
├── docs
│
├── builder.py
├── discovery.py
├── loader.py
├── models.py
├── visualizer.py
└── README.md
```

---

## 5. Core Components

### discovery.py

Handles discovery of available timers and services.

Responsibilities include:

* Timer enumeration
* Service enumeration
* Unit discovery
* Systemd resource identification

### loader.py

Loads and parses timer and service configuration.

Responsibilities include:

* Unit loading
* Timer parsing
* Service parsing
* Configuration extraction

### builder.py

Constructs higher-level Systemd models from parsed configuration data.

Responsibilities include:

* Model construction
* Relationship assembly
* Schedule integration

### visualizer.py

Provides schedule interpretation and visualization support.

Responsibilities include:

* Calendar schedule interpretation
* Monotonic schedule interpretation
* Visualization support

---

## 6. GUI Components

### systemd_tasks_window.py

Provides Systemd task presentation and interaction workflows.

### visualizer_widget.py

Provides graphical visualization of Systemd schedules.

### monotonic_visualizer_widget.py

Provides visualization support for monotonic timer schedules.

---

## 7. Data Models

The primary scheduler representation is:

```python
SystemdTask
```

A SystemdTask is composed of:

```text
SystemdTask
├── SystemdTimerUnit
├── SystemdServiceUnit
└── SystemdScheduleDescriptor
```

### ParsedUnitSection

Represents a parsed Systemd configuration section.

Responsibilities include:

* Key/value entries
* Section comments
* Inline comments

### ParsedUnitFile

Represents a parsed Systemd unit file structure.

Responsibilities include:

* Section storage
* File-level comments
* Configuration organization

### SystemdServiceUnit

Represents a Systemd service unit.

Responsibilities include:

* Service description
* Execution command storage
* Working directory information
* Environment definitions
* User and group information

### SystemdTimerUnit

Represents a Systemd timer unit.

Responsibilities include:

* Timer schedules
* Next execution information
* Previous execution information
* Timer associations
* Persistence settings

### SystemdScheduleDescriptor

Represents interpreted schedule information.

Responsibilities include:

* Calendar schedules
* Monotonic schedules
* Accuracy settings
* Randomization settings
* Persistence settings
* Schedule metadata

### SystemdTask

Represents a complete scheduled Systemd task.

Simplified accessors include:

```python
task.name
task.calendar
task.command
task.enabled
task.active
```

SystemdTask serves a role similar to CronEntry within the cron subsystem.

---

## 8. Architectural Boundaries

The systemd package is responsible for:

* Reading Systemd configuration
* Parsing unit files
* Building scheduler models
* Interpreting schedules
* Visualizing schedules

The systemd package is not responsible for:

* Main window orchestration
* Application navigation
* User management
* Session management
* Scheduler persistence

Those responsibilities belong to higher application layers.

---

## 9. Architectural Invariants

### Strongly Typed Models

Systemd configuration should be represented by strongly typed models rather than ad-hoc dictionaries whenever practical.

### Separation of Concerns

Discovery, loading, parsing, visualization, and presentation remain separate responsibilities.

### Scheduler Independence

Systemd functionality remains isolated from cron functionality.

### Model Reuse

SystemdTask shall serve as the primary scheduler representation used outside the subsystem.

### View Separation

User interface components consume models but do not perform Systemd discovery or parsing operations.

---

## 10. Implementation Notes

The Systemd subsystem is evolving toward a model-driven architecture centered around:

```python
SystemdTask
```

Supporting models include:

* ParsedUnitSection
* ParsedUnitFile
* SystemdServiceUnit
* SystemdTimerUnit
* SystemdScheduleDescriptor

Future enhancements should prioritize reuse of strongly typed models rather than introducing parallel dictionary-based representations.

---

## 11. Documentation

### 11.1 Navigation

* [Root README.md](../README.md)

### 11.2 Related Documents

* [views/docs/BaseSchedulerView.md](../views/docs/BaseSchedulerView.md)
* [views/docs/CronView.md](../views/docs/CronView.md)
* [views/docs/SystemdView.md](../views/docs/SystemdView.md)
* [logic/README.md](../logic/README.md)
* [models/README.md](../models/README.md)