# Systemd

**Title:** Systemd Integration
**Suite:** TaskScheduler
**Maintainer:** Leon McClatchey, Linktech Engineering LLC
**License:** MIT
**Requires:** PythonTools, systemd
**Status:** Active Development
**Last Updated:** 2026-12-29

## Table of Contents
1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Package-structure](#4-package-structure)
5. [Core-components](#5-core-components)
6. [Gui-integration](#6-gui-integration)
7. [Implementation-status](#7-implementation-status)
8. [Documentation](#8-documentation)

## 1. Overview

The Systemd package provides integration between TaskScheduler and the Linux systemd service manager.

It supports the discovery, loading, parsing, modeling, and interpretation of systemd services and timers.

The subsystem also provides configuration editing and schedule visualization capabilities through its associated GUI components.

Systemd functionality is implemented independently of cron while maintaining a consistent scheduler management experience within TaskScheduler.

Detailed technical documentation is maintained in the docs/ directory.

---

## 2. Purpose

The Systemd subsystem provides the foundation for managing systemd-based scheduled tasks within TaskScheduler.

Its primary responsibilities include:
* Discovering systemd services and timers
* Loading and parsing unit configurations
* Converting native configuration into structured application models
* Interpreting calendar and monotonic timer schedules
* Supporting service and timer configuration editing
* Providing schedule visualization
* Integrating systemd functionality with the TaskScheduler GUI

The subsystem is designed to support both user-level and system-level systemd management.

Initial development focuses on user-level services and timers.

---

## 3. Architecture

The Systemd subsystem separates operating system interaction, configuration processing, application models, and user interface responsibilities.

Its primary architectural layers are:

| Layer | Responsibility |
| *--- | *--- |
| Discovery | Identify available systemd services and timers |
| Loading |	Retrieve systemd unit configurations |
| Parsing |	Interpret native unit file contents |
| Conversion | Translate schedule and configuration representations |
| Models | Represent systemd resources as structured application objects |
| Editing |	Support configuration editing workflows |
| GUI |	Present and manage systemd resources |

The architecture emphasizes:
* Separation of concerns
* Strongly typed models
* Preservation of existing configuration
* Isolation from cron-specific functionality
* Reusable configuration processing
* Separation of GUI presentation from systemd operations

Detailed architectural documentation is maintained under docs/.

---

## 4. Package Structure

The current package organization is:
```Plain Text
systemd/
├── docs/
├── gui/
│
├── __init__.py
├── builder.py
├── calendar_converter.py
├── compatibility.py
├── directive_policy.py
├── discovery.py
├── loader.py
├── models.py
├── parsers.py
├── schedule_converter.py
├── service_editor_panel.py
├── systemd_editor.py
├── systemd_table.py
├── timer_editor_panel.py
│
└── README.md
```

Python-generated cache directories are excluded.

| Directory | Responsibilities |
| *--- | *--- |
| Directory | Responsibility |
| docs/ | Detailed Systemd subsystem documentation |
| gui/ | Systemd-specific GUI components and associated documentation |

The gui/ directory maintains its own README and documentation hierarchy.

---

## 5. Core Components

The following modules provide the primary Systemd integration functionality.

| Module | Responsibility |
| *--- | *--- |
| __init__.py |	Package initialization |
| builder.py | Construction of structured Systemd application models |
| calendar_converter.py | Conversion and interpretation of calendar schedules |
| compatibility.py | Compatibility support for Systemd integration |
| directive_policy.py |	Directive configuration policies and constraints |
| discovery.py | Discovery of systemd services and timers |
| loader.py	| Loading of systemd unit configurations |
| models.py | Structured models representing systemd resources |
| parsers.py | Parsing of native systemd configuration |
| schedule_converter.py	| Conversion of schedule representations |

Detailed descriptions, implementation considerations, and architectural constraints belong in the corresponding documents under docs/.

### Configuration and Editing Components

The package also contains modules supporting configuration editing and presentation.

| Module | Responsibility |
| *--- | *--- |
| service_editor_panel.py |	Service configuration editing interface |
| systemd_editor.py | Systemd configuration editor |
| systemd_table.py | Tabular presentation of systemd resources |
| timer_editor_panel.py | Timer configuration editing interface |

These modules participate in the Systemd editing workflow.

Their detailed behavior, validation rules, and interface responsibilities should be documented separately from this package index.

---

## 6. GUI Integration

The Systemd subsystem provides graphical interfaces for viewing, interpreting, and editing systemd resources.

GUI functionality includes:
* Service and timer presentation
* Service configuration editing
* Timer configuration editing
* Directive selection and management
* Schedule visualization
* Configuration validation feedback

GUI-specific documentation is maintained independently within the GUI package.

See: [gui/README.md](gui/README.md)

The GUI documentation covers interface organization, component responsibilities, interaction workflows, and presentation behavior.

---

## 7. Implementation Status

Systemd integration is under active development.

### Established Functionality
* Service and timer discovery
* Unit configuration loading and parsing
* Structured Systemd models
* Calendar and monotonic schedule interpretation
* Schedule visualization
* Service and timer editor interfaces
* Unit directive editing controls

### Development Focus

Current development emphasizes:
* Completing configuration editing workflows
* Expanding configuration validation
* Preserving existing unit configuration and metadata
* Connecting editor state to structured models
* Implementing configuration persistence
* Supporting installation and management of systemd units

### Future Development

Planned enhancements include:
* System-level service and timer management
* Scope-dependent configuration controls
* Remote systemd management
* Additional service and timer lifecycle operations

Implementation status should be updated as capabilities are completed and validated.

---

## 8. Documentation

Detailed technical documentation is organized by subsystem responsibility.

This README serves as the primary navigation entry point for the Systemd package.

### 8.1 Navigation
| Location | Description |
| *--- | *--- |
| docs/ | Systemd architecture, models, processing, and implementation details |
| [gui/README.md](gui/README.md) |	GUI subsystem overview and documentation index |
| gui/docs/ | Detailed GUI component documentation |
| [TaskScheduler README.md](../../README.md) | Parent TaskScheduler documentation |

### 8.2 Related Documents

The following subjects are maintained within the Systemd documentation hierarchy:

### Core Systemd Documentation
* Architecture and component responsibilities
* Discovery and unit loading
* Configuration parsing
* Data models
* Schedule conversion
* Directive policies
* Architectural boundaries and invariants

### GUI Documentation
* Systemd editor architecture
* Service editor components
* Timer editor components
* Configuration interaction workflows
* Validation and user feedback
* Schedule visualization

Documentation should remain consistent with the implemented architecture and distinguish completed functionality from planned capabilities.