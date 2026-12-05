# Archive Browser

**Suite:** Linktech Engineering Tools Suite  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** TaskScheduler, PythonTools ArchiveManager  
**Last Updated:** 2026-12-05

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [Archive Navigation](#4-archive-navigation)
5. [Archive Display](#5-archive-display)
6. [Archive Restoration](#6-archive-restoration)
7. [Error Handling](#7-error-handling)
8. [Testing](#8-testing)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The Archive Browser provides a deterministic interface for viewing and restoring archived configuration artifacts.

Archives are presented in chronological order with the newest archive displayed first. Operators may browse available archives, inspect archive contents, and selectively restore archived configurations.

The component is currently used for cron archive restoration and is designed to support future archive-backed workflows.

---

## 2. Purpose

The Archive Browser exists to provide:

* Archive visibility
* Archive inspection
* Deterministic navigation
* Configuration recovery
* Safe restoration workflows

The browser itself does not perform installation operations. Installation is delegated to the appropriate subsystem manager.

---

## 3. Architecture

The Archive Browser operates as a UI component and relies upon PythonTools ArchiveManager services.

```text
MainWindow
    │
    ▼
ArchiveBrowserDialog
    │
    ▼
ArchiveManager
    │
    ▼
Archive Files
```

Responsibilities:

* MainWindow initiates archive browsing.
* ArchiveBrowserDialog displays archives.
* ArchiveManager loads archive content and metadata.
* Subsystem managers perform restoration.

---

## 4. Archive Navigation

Archives are displayed newest-first.

Navigation controls include:

* Newer
* Older
* Install
* Cancel

Navigation never moves outside valid archive boundaries.

When viewing the newest archive:

```text
Newer
```

is disabled.

When viewing the oldest archive:

```text
Older
```

is disabled.

---

## 5. Archive Display

The Archive Browser displays:

* Archive position
* Filename
* Timestamp
* Subsystem
* Archive size
* Compression status
* Archive contents

Archive contents are loaded on demand through ArchiveManager.

Content is displayed read-only.

---

## 6. Archive Restoration

Archive restoration is initiated by selecting:

```text
Install
```

The browser returns the selected archive to the caller.

The caller is responsible for:

* Validation
* Installation
* State refresh
* Dirty flag management
* Error handling

Successful restoration updates the active editor to reflect the restored configuration.

---

## 7. Error Handling

The Archive Browser handles:

### Missing Archives

Displays:

```text
No archives available
```

### Archive Loading Errors

Examples include:

* Missing files
* Invalid metadata
* Corrupted archives
* Invalid content

Errors are displayed in the preview area while allowing archive navigation to continue.

### Installation Errors

Installation errors are handled by the subsystem manager and presented to the operator.

---

## 8. Testing

Archive Browser testing uses:

* pytest
* pytest-qt

Current tests verify:

* Initial archive selection
* Older navigation
* Newer navigation
* Navigation boundaries
* Archive selection
* Installation selection workflow

---

## 9. Architectural Invariants

1. Archives are displayed newest-first.
2. Archive contents are read-only.
3. Navigation never exceeds archive bounds.
4. Archive browsing does not modify archives.
5. Installation always requires explicit operator action.
6. Archive restoration is delegated to the owning subsystem.
7. Browser behavior is deterministic for a given archive history.

---

## 10. Documentation

### 10.1 Navigation

* [Root README.md](../../README.md)
* [UI Index](index.md)

### 10.2 Related Documents

* [Cron.md](../core/Cron.md)
* [System.md](../core/Systemd.md)
* [Env.md](../core/Env.md)
* [Testing.md](../dev/Testing.md)
* [Architecture.md](../Architecture.md)
* [Operations.md](../Operations.md)