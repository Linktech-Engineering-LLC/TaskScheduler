# Logic

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools  
**Last Updated:** 2026-12-07

---

# Table of Contents

1. [Overview](#1-overview)
2. [Components](#2-components)
3. [Responsibilities](#3-responsibilities)
4. [Architectural Boundaries](#4-architectural-boundaries)
5. [Architectural Invariants](#5-architectural-invariants)
6. [Documentation](#6-documentation)

---

# 1. Overview

The `logic` package contains the business logic layer for TaskScheduler.

Managers within this package provide a clean separation between user interface components, operating system interactions, session management, and data models.

The logic layer is responsible for transforming application data into operating system actions while remaining independent of GUI implementation details.

---

# 2. Components

The package currently contains the following managers:

* CronManager
* EnvManager
* HostManager
* SSHManager
* SystemdManager
* UserManager

Each manager owns a distinct area of responsibility.

---

# 3. Responsibilities

The logic layer is responsible for:

* Managing cron entries
* Managing environment variables
* Managing hosts and connections
* Managing SSH operations
* Managing systemd units
* Managing user information
* Interacting with active sessions
* Translating models into operating system commands
* Performing validation and execution logic

The logic layer should not contain user interface code.

---

# 4. Architectural Boundaries

The logic package operates between the user interface and the operating system.

```text
GUI
 │
 ▼
Logic
 │
 ▼
Sessions
 │
 ▼
Operating System
```

Managers should work with:

* Models
* Sessions
* Configuration
* Supporting services

Managers should not directly manipulate GUI widgets.

---

# 5. Architectural Invariants

The following invariants apply to all managers within the logic package.

## Business Logic Ownership

Business logic belongs in manager classes.

GUI components should remain focused on presentation.

## Session Abstraction

Operating system interaction should occur through session objects whenever possible.

Managers should avoid direct execution of operating system commands outside established session abstractions.

## Model-Based Operation

Managers should exchange structured model objects rather than raw text whenever practical.

## Separation of Responsibilities

Each manager should own a single functional domain.

Responsibilities should not overlap between managers.

## Documentation Requirements

All managers should provide corresponding documentation within:

```text
logic/docs/
```

when functionality becomes sufficiently complex to warrant standalone documentation.

---

# 6. Documentation

## 6.1 Navigation

* [Root README.md](../../README.md)
* Architecture.md
* UserGuide.md

## 6.2 Related Documents

* [CronManager.md](docs/CronManager.md)
* docs/EnvManager.md
* docs/HostManager.md
* docs/SSHManager.md
* docs/SystemdManager.md
* docs/UserManager.md