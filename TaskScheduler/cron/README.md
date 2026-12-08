# TaskScheduler Cron Module

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Components](#4-components)
5. [Data Flow](#5-data-flow)
6. [User Interface](#6-user-interface)
7. [Dependencies](#7-dependencies)
8. [Design Principles](#8-design-principles)
9. [Future Enhancements](#9-future-enhancements)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Cron module provides cron management functionality for TaskScheduler.

It is responsible for loading, displaying, editing, executing, archiving, and saving user crontab entries. The module presents a graphical interface while preserving compatibility with standard Linux cron infrastructure.

---

## 2. Purpose

The purpose of the Cron module is to provide a safe and user-friendly interface for managing scheduled tasks.

Key objectives include:

* Native Linux crontab compatibility
* Safe editing workflows
* Archive-based recovery
* Explicit save and reload operations
* Manual task execution
* Future migration support to systemd timers

---

## 3. Architecture

The Cron module follows a layered architecture.

```text
CronManager
    ↓
CronView
    ↓
CronTableWidget
    ↓
User Interaction
```

The manager layer is responsible for cron parsing, serialization, archive management, execution, and persistence.

The view layer is responsible for displaying and editing cron entries.

---

## 4. Components

The Cron module currently consists of the following major components:

### Data Models

* CronEntry

### User Interface

* CronView
* CronTableWidget
* CronJobEditor

### Business Logic

* CronManager

### Supporting Components

* ExecutionScope
* EnvironmentVariable
* ArchiveBrowserDialog

---

## 5. Data Flow

### Loading

```text
Crontab
    ↓
CronManager
    ↓
CronEntry Objects
    ↓
CronView
```

### Saving

```text
CronView
    ↓
CronManager
    ↓
Archive Current Crontab
    ↓
Install Updated Crontab
```

### Archive Recovery

```text
ArchiveBrowserDialog
    ↓
ArchiveEntry Selection
    ↓
CronManager
    ↓
CronView
    ↓
Save
```

---

## 6. User Interface

The Cron user interface provides:

### Environment Variable Management

* Add
* Edit
* Delete
* Enable
* Disable

### Scheduled Task Management

* Add
* Edit
* Delete
* Enable
* Disable
* Execute

### Action Operations

* Save
* Reload
* Previous
* Transfer

### Archive Browser

The archive browser allows previously archived crontabs to be viewed and loaded into the editor without immediately affecting the live system.

Loaded archives must be explicitly saved before installation.

---

## 7. Dependencies

The Cron module depends on:

### TaskScheduler Components

* ExecutionScope
* EnvironmentVariable

### PythonTools Components

* ArchiveManager
* ArchiveEntry
* ArchiveBrowserDialog
* BaseSession
* LoggerMixin

### Third-Party Libraries

* PySide6

### Operating System Components

* Linux Cron
* crontab command

---

## 8. Design Principles

### Native Compatibility

Cron files should remain fully compatible with standard Linux cron implementations.

### Explicit Actions

All system modifications shall require an intentional save operation.

### Archive First

Live crontabs should be archived before installation of modified content.

### Session Agnostic

CronManager should operate against the BaseSession abstraction and remain independent of LocalSession or SSHSession implementations.

### Recovery Friendly

Historical versions should be accessible through archive browsing.

---

## 9. Future Enhancements

Planned enhancements include:

* System crontab support
* Service account management
* Archive comparison tools
* Search and filtering
* Cron validation utilities
* Cron import/export
* Systemd migration assistance
* Remote cron management

---

## 10. Documentation

### 10.1 Navigation

* [Root README.md](../../README.md)
* [CronEntry.md](docs/CronEntry.md)
* [CronEditor.md](docs/CronJobEditor.md)
* [CronTable.md](docs/CronTableWidget.md)
* [CronView.md](../views/docs/CronView.md)

### 10.2 Related Documents

* [CronManager.md](../logic/docs/CronManager.md)
* ../models/docs/ExecutionScope.md
* ../environment/README.md
* ../ui/README.md