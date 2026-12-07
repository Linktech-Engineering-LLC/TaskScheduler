# CronManager

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PythonTools, crontab  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. [Overview](#1-overview)
2. [Responsibilities](#2-responsibilities)
3. [Loading Crontabs](#3-loading-crontabs)
4. [Parsing and Serialization](#4-parsing-and-serialization)
5. [Archive Management](#5-archive-management)
6. [Crontab Installation](#6-crontab-installation)
7. [Cron Execution](#7-cron-execution)
8. [Temporary File Management](#8-temporary-file-management)
9. [Architectural Invariants](#9-architectural-invariants)
10. [Documentation](#10-documentation)

---

## 1. Overview

The `CronManager` is the primary business logic component responsible for managing user crontabs within TaskScheduler.

It provides functionality to:

* Load user crontabs
* Parse cron schedules into application models
* Parse environment variables
* Preserve comments and disabled entries
* Generate valid crontab output
* Archive existing crontabs before changes
* Install updated crontabs
* Execute individual cron commands for testing
* Access and restore archived crontab versions

The manager serves as the integration point between the session layer, cron models, archive system, and operating system cron facilities.

---

## 2. Responsibilities

The CronManager is responsible for:

* Reading user crontabs
* Parsing cron schedules into `CronEntry` objects
* Parsing environment variables into `EnvironmentVariable` objects
* Preserving comments during edits
* Preserving disabled cron entries
* Generating valid crontab files
* Managing backup archives
* Installing modified crontabs
* Executing cron commands for testing and validation
* Loading archived crontab versions

The manager contains business logic only and does not directly interact with GUI widgets.

---

## 3. Loading Crontabs

User crontabs are loaded through the active session.

For the current user:

```bash
crontab -l
```

For another user:

```bash
crontab -u username -l
```

The loaded crontab is parsed and converted into:

* `CronEntry`
* `EnvironmentVariable`

objects suitable for editing within TaskScheduler.

If the operating system reports that no crontab exists, the manager returns empty collections rather than raising an exception.

---

## 4. Parsing and Serialization

CronManager supports the standard cron constructs commonly found in user crontabs.

### Standard Cron Entries

```cron
*/5 * * * * /usr/local/bin/script.sh
```

These entries are converted into `CronEntry` objects.

### Environment Variables

```cron
PATH=/usr/local/bin
MAILTO=root
```

These entries are converted into `EnvironmentVariable` objects.

### Boot Entries

```cron
@reboot /usr/local/bin/startup.sh
```
*Boot schedules are detected and marked as reboot tasks*

### Comments

```cron
# Nightly Database Backup
0 2 * * * /opt/backup.sh
```

Comments immediately preceding an entry are associated with that entry.

### Inline Comments

```cron
*0 2 * * * /opt/backup.sh # Nightly Database Backup
```

Inline comments are also preserved.

### Disabled Entries

```cron
#\ 0 2 * * * /opt/backup.sh
```

TaskScheduler uses the special `#\` prefix to represent disabled cron entries while retailing their schedule and command definition.

When a crontab is saved, all supported constructs are serialized back into valid crontab format.

---

## 5. Archive Management

Before a modified crontab is installed:

1. The currently active crontab is loaded.
2. The active crontab is serialized.
3. The serialized version is archived.
4. The updated version is installed.

Archives are managed through the PythonTools `ArchiveManager`.

Archive *identifiers* use the format:

```text
cron_<use*name>
```

Example:

```text
cron_leon
```

This process provides version history and allows earlier crontab revisions to be reviewed or restored.

---

## 6. Crontab Installation

Updated crontabs are installed using the operating system:

```bash
*crontab* atomic.
```

If installation fails, the currently active crontab remains unchanged.

---

## 7. Cron Execution

CronManager can execute an individual cron command without waiting for the cron daemon.

This functionality is intended for:

* Testing
* Validation
* Troubleshooting
* Development

Commands are executed through the active session and respect the selected execution scope.

Execution output is returned to the caller and may be displayed within the user interface.

---

## 8. Temporary File Management

The Linux `crontab` utility requires a physical file during installation.

Temporary files are created beneath the configured:

```text
paths.temp_root
```

directory.

Temporary files:

* Are automatically generated
* Are written using UTF-8 encoding
* Are removed after installation
* Are recreated for every save operation

If a temporary file cannot be created or written, the save operation is aborted.

---

## 9. Architectural Invariants

The following architectural invariants must remain true for all future modifications to CronManager.

### Archive Before Modification

The currently installed crontab must always be archived before an updated version is installed.

This ensures changes can be reviewed or restored if necessary.

### Atomic Installation

Crontab updates must be installed using the operating system `crontab` command.

Partial updates are not permitted.

If installation fails, the active crontab must remain unchanged.

### Parser Reuse

Archived crontabs and live crontabs must use the same parsing logic.

The `_parse_cron()` method is the authoritative parser implementation.

### Comment Preservation

Comments loaded from a crontab must survive a load-modify-save cycle whenever possible.

This includes:

* Standalone comments
* Inline comments

### Disabled Entry Preservation

Disabled cron entries must be represented using:

```text
#\
```

and must retain:

* Schedule
* Command
* Comments

while appearing disabled within the application.

### Environment Variable Preservation

Environment variables must be preserved independently of cron entries and must maintain their associated comments.

### Temporary File Isolation

Generated crontab files must only be written beneath the configured temporary directory.

CronManager must never modify arbitrary files during installation.

### Scope Separation

CronManager currently supports user crontabs only.

User crontab logic and future system crontab logic must remain clearly separated implementations.

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)
* UserGuide.md
* Architecture.md
* Testing.md

## 10.2 Related Documents

* [CronEntry.md](../../cron/docs/CronEntry.md)
* [EnvironmentVariable.md](../../models/docs/EnvironmentVariable.md)
* [models/README.md](../../models/README.md)
