# Testing

**Suite:** Linktech Engineering Tools Suite  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** Python 3.12+, pytest, pytest-qt  
**Last Updated:** 2026-12-05

---

## Table of Contents

1. [Overview](#1-overview)
2. [Testing Philosophy](#2-testing-philosophy)
3. [Test Structure](#3-test-structure)
4. [Test Categories](#4-test-categories)
5. [Running Tests](#5-running-tests)
6. [GUI Testing](#6-gui-testing)
7. [Mocking Requirements](#7-mocking-requirements)
8. [Continuous Integration](#8-continuous-integration)
9. [Testing Invariants](#9-testing-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

TaskScheduler uses automated testing to verify deterministic behavior, configuration handling, parsing logic, and user interface state transitions.

The testing strategy emphasizes reproducibility, isolation, and validation of architectural invariants.

All tests must execute without modifying the host system.

---

## 2. Testing Philosophy

TaskScheduler follows several testing principles:

* Deterministic execution
* Repeatable results
* Isolation from production systems
* No dependence on external services
* Explicit validation of invariants

Testing focuses on behavior and outcomes rather than implementation details.

---

## 3. Test Structure

```text
tests/
├── logic/
├── ui/
├── models/
└── fixtures/
```

### Logic Tests

Logic tests validate:

* Parsing
* Serialization
* Configuration handling
* Archive operations
* Validation rules

### UI Tests

UI tests validate:

* Dialog behavior
* Widget state transitions
* Navigation logic
* User interactions

---

## 4. Test Categories

### Unit Tests

Unit tests validate individual components in isolation.

Examples:

* CronManager
* EnvironmentManager
* SystemdManager
* Archive integration

### Integration Tests

Integration tests validate interactions between components.

Examples:

* Manager orchestration
* Configuration loading
* Archive restoration workflows

### UI Tests

UI tests validate:

* Dialog initialization
* Navigation behavior
* User actions
* Selection workflows

---

## 5. Running Tests

### Install Development Dependencies

```bash
pip install -e .[dev]
```

### Run All Tests

```bash
pytest
```

### Run Logic Tests

```bash
pytest tests/logic
```

### Run UI Tests

```bash
pytest tests/ui
```

### Verbose Output

```bash
pytest -v
```

---

## 6. GUI Testing

TaskScheduler uses:

* PySide6
* pytest-qt

GUI tests use the `qtbot` fixture provided by pytest-qt.

Example validation areas include:

* Button actions
* Dialog navigation
* Widget state changes
* Selection handling

Current examples include:

* ArchiveBrowserDialog navigation
* Archive selection workflow
* Navigation boundary enforcement

---

## 7. Mocking Requirements

System interactions shall be mocked whenever possible.

Examples include:

* SSH sessions
* Remote hosts
* Sudo operations
* Systemd commands
* Cron commands

Tests shall not depend upon:

* Network connectivity
* Remote servers
* System configuration state

---

## 8. Continuous Integration

All tests executed in CI must:

* Run non-interactively
* Require no user input
* Avoid modifying production resources
* Produce deterministic results

Test failures shall cause workflow failure.

---

## 9. Testing Invariants

The following invariants apply to all tests:

1. Tests are deterministic.
2. Tests do not alter production systems.
3. Tests do not require Internet access.
4. Tests do not rely on execution order.
5. Mock data shall be explicit.
6. GUI tests shall validate behavior, not appearance.
7. Identical inputs shall produce identical results.

### Archive Browser Invariants

1. Newest archive is selected initially.
2. Older navigation increases archive index.
3. Newer navigation decreases archive index.
4. Navigation never exceeds archive bounds.
5. Install returns the selected archive.

---

## 10. Documentation

### 10.1 Navigation

* [Root README.md](../../README.md)
* [Structure.md](Structure.md)

### 10.2 Related Documents

* [ArchiveBrowser.md](../ui/ArchiveBrowser.md)
* [Cron.md](../core/Cron.md)
* [Architecture.md](../Architecture.md)
* [Operations.md](../Operations.md)
* [Packaging.md](Packaging.md)