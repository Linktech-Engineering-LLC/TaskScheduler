# Models

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, PythonTools  
**Last Updated:** 2026-12-07

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [EnvironmentVM](#3-environmentvm)
4. [SchedulerCaps](#4-schedulercaps)
5. [ExecutionScope](#5-executionscope)
6. [Usage](#6-usage)
7. [Architectural Boundaries](#7-architectural-boundaries)
8. [Architectural Invariants](#8-architectural-invariants)
9. [Implementation Notes](#9-implementation-notes)
10. [Documentation](#10-documentation)

## 1. Overview

The models package contains the structured data models used throughout TaskScheduler.

Models provide a deterministic representation of application state and are used to exchange information between user interface components, business logic managers, and supporting services.

The models package should remain independent of user interface implementation details.

## 2. Purpose

The purpose of the models package is to provide:

* Shared data structures
* Strongly typed application state
* Consistent interfaces between components
* Reduced reliance on dictionaries and unstructured data

Models should represent data rather than business logic.

## 3. EnvironmentVM

The EnvironmentVM model represents environment variable information displayed and edited by TaskScheduler.

Typical responsibilities include:

* Variable names
* Variable values
* Display state
* Editor integration

EnvironmentVM serves as the presentation model for environment variable operations.

## 4. SchedulerCaps

The SchedulerCaps model describes scheduler capabilities available on a system.

Capabilities may include:

* Cron availability
* Systemd availability
* Environment management support
* Platform-specific scheduler behavior

SchedulerCaps allows the application to adapt functionality based on operating system capabilities.

## 5. ExecutionScope

ExecutionScope describes the execution context for an operation.

Fields include:

* scope
* user
* host
* needs_sudo

ExecutionScope is used by manager classes to determine where and how operations should be executed.

## 6. Usage

Models are consumed by:

* UI components
* Logic managers
* Services
* Session integrations

Models should be passed between components rather than exchanging raw dictionaries whenever practical.

## 7. Architectural Boundaries

Models are responsible for representing state.

Models are not responsible for:

* User interface behavior
* Command execution
* Session management
* Operating system interaction

Those responsibilities belong to other layers of the application.

## 8. Architectural Invariants

The following invariants apply to all models.

### State Representation

Models exist to represent application state.

### Business Logic Separation

Business logic should remain outside model implementations whenever possible.

### Strong Typing

Models should provide explicit and predictable field definitions.

### Reusability

Models should be reusable across user interface, logic, and service layers.

### Deterministic Behavior

Models should avoid hidden side effects.

## 9. Implementation Notes

New models should be added when structured application state is shared by multiple components.

Temporary or component-specific state should remain within the owning component whenever practical.

## 10. Documentation

### 10.1 Navigation

* [Root README.md](../../README.md)

### 10.2 Related Documents

* [logic/README.md](../logic/README.md)
* [cron/README.md]()../cron/README.md)
* ../environment/README.md