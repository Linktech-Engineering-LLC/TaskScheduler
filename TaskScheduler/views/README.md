# Views

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools  
**Last Updated:** 2026-12-08

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [BaseSchedulerView](#3-baseschedulerview)
4. [CronView](#4-cronview)
5. [SystemdView](#5-systemdview)
6. [Usage](#6-usage)
7. [Architectural Boundaries](#7-architectural-boundaries)
8. [Architectural Invariants](#8-architectural-invariants)
9. [Implementation Notes](#9-implementation-notes)
10. [Documentation](#10-documentation)

## 1. Overview

The views package contains the primary scheduler user interface views used by TaskScheduler.

Views provide scheduler-specific presentation, CRUD orchestration, selection handling, and state management while delegating business logic to manager classes and supporting services.

The package currently supports both Cron and Systemd scheduler implementations through a shared BaseSchedulerView architecture.

## 2. Purpose

The purpose of the views package is to provide:

* Scheduler-specific user interfaces
* Shared scheduler layout infrastructure
* View-level state management
* Scheduler CRUD orchestration
* Common action handling

Views should remain focused on presentation and workflow coordination rather than business logic execution.

## 3. BaseSchedulerView

BaseSchedulerView provides shared scheduler infrastructure.

Responsibilities include:

* Scheduler section layout
* Scheduled task section layout
* Actions section layout
* Shared action buttons
* Dirty-state management
* Shared scheduler signals

BaseSchedulerView serves as the foundation for all scheduler implementations.

## 4. CronView

CronView provides the Cron scheduler implementation.

Responsibilities include:

* Cron task management
* Environment variable management
* Cron table integration
* Cron editor integration
* Selection synchronization
* Cron view state handling

Primary data model:

* CronEntry

## 5. SystemdView

SystemdView provides the Systemd scheduler implementation.

Responsibilities include:

* Systemd task presentation
* Systemd timer management
* Systemd service integration
* Systemd editor integration
* Selection synchronization
* Systemd view state handling

Primary data model:

* SystemdTask

## 6. Usage

Views are instantiated by MainWindow and hosted within the application view stack.

Views communicate through signals and delegate scheduler operations to the corresponding manager classes.

Examples include:

* CronManager
* SystemdManager
* EnvironmentController

## 7. Architectural Boundaries

Views are responsible for:

* User interaction
* Selection handling
* Display state
* Workflow orchestration

Views are not responsible for:

* Scheduler persistence
* Command execution
* Session management
* Operating system interaction

Those responsibilities belong to manager and service layers.

## 8. Architectural Invariants

The following invariants apply to all scheduler views.

### Shared Scheduler Layout

All scheduler views inherit from BaseSchedulerView.

### Presentation Separation

Views coordinate presentation and interaction but do not implement scheduler business logic.

### Signal-Based Communication

Views communicate with MainWindow using Qt signals.

### Dirty-State Management

Scheduler modifications must be reflected through view dirty-state tracking.

### Scheduler Extensibility

New scheduler implementations should derive from BaseSchedulerView whenever practical.

## 9. Implementation Notes

The BaseSchedulerView architecture was introduced to eliminate duplicated scheduler user interface construction between Cron and Systemd implementations.

Additional scheduler implementations should integrate through the shared BaseSchedulerView infrastructure.

## 10. Documentation

### 10.1 Navigation

* [Root README.md](../README.md)

### 10.2 Related Documents

* [cron/README.md](../cron/README.md)
* [systemd/README.md](../systemd/README.md)
* [docs/CronView.md](docs/CronView.md)
* [docs/BaseSchedulerView.md](docs/BaseSchedulerView.md)