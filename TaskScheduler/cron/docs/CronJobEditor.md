# CronJobEditor

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, CronEntry  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Architecture](#3-architecture)
4. [User Interface Layout](#4-user-interface-layout)
5. [Scheduling Controls](#5-scheduling-controls)
6. [State Management](#6-state-management)
7. [Validation](#7-validation)
8. [Invariants](#8-invariants)
9. [Examples](#9-examples)
10. [Documentation](#10-documentation)

---

## 1. Overview

The CronJobEditor provides a graphical interface for creating and modifying CronEntry objects.

Instead of requiring users to manually construct cron expressions, the editor presents selectable controls for months, days, weekdays, hours, and minutes. The resulting selections are converted into a CronEntry instance suitable for storage and installation.

---

## 2. Purpose

The editor is responsible for:

* Creating new scheduled tasks
* Editing existing scheduled tasks
* Collecting command and task metadata
* Generating CronEntry objects
* Providing visual schedule construction
* Enforcing entry validation before acceptance

The editor shall remain independent of cron installation logic and archive management.

---

## 3. Architecture

The editor is composed of three primary sections:

```text
CronJobEditor
├── Task Details
├── Schedule Editor
└── Action Buttons
```

Supporting classes include:

* CronButtonGroup
* MinuteGroup

The editor consumes metadata defined by CronField and scheduling presets defined by MinutePreset.

---

## 4. User Interface Layout

### Task Details

The Task Details section contains:

* Command
* Comment
* Enable this task
* Run at system bootup
* Run every day

### Schedule Editor

The schedule editor contains:

* Months Selection
* Days of Month Selection
* Days of Week Selection
* Hours Selection
* Minutes Selection

Selections are performed using checkable buttons rather than textual cron expressions.

### Action Buttons

The dialog provides:

* OK
* Cancel

---

## 5. Scheduling Controls

### Months

Allows selection of one or more months.

Selections are derived from the MONTHS CronField definition.

### Days of Month

Allows selection of specific calendar days.

Selections are derived from the DAYS CronField definition.

### Days of Week

Allows selection of weekdays.

Selections are derived from the WEEKDAYS CronField definition.

### Hours

Allows selection of execution hours.

Selections are derived from the HOURS CronField definition.

### Minutes

Allows selection of execution minutes.

Selections are derived from the MINUTES CronField definition.

### Minute Presets

The editor provides predefined minute interval shortcuts.

Available presets include:

* All Minutes
* Every 2 Minutes
* Every 3 Minutes
* Every 4 Minutes
* Every 5 Minutes
* Every 10 Minutes
* Every 15 Minutes
* Every 30 Minutes

Preset selection automatically updates the minute button grid.

---

## 6. State Management

### Standard Mode

In Standard Mode, all scheduling controls remain available.

The user may select any valid cron schedule combination.

### Daily Mode

When Daily Mode is enabled:

* Boot Mode is disabled
* Month selections are disabled
* Day selections are disabled
* Weekday selections are disabled

The resulting schedule executes every day.

### Boot Mode

When Boot Mode is enabled:

* Daily Mode is disabled
* Month selections are disabled
* Day selections are disabled
* Weekday selections are disabled
* Hour selections are disabled
* Minute selections are disabled

The resulting CronEntry will be configured as an @reboot task.

---

## 7. Validation

Validation occurs before the dialog is accepted.

### Required Fields

The following fields must contain values:

* Command
* Comment

### Entry Validation

After constructing a CronEntry object, validation is delegated to:

```python
CronEntry.validate()
```

Validation failures are presented to the user and prevent the dialog from closing.

---

## 8. Invariants

The following invariants shall always remain true.

### Dialog Behavior

* Invalid entries shall not be accepted.
* Empty commands shall be rejected.
* Empty comments shall be rejected.

### Boot Mode

* Boot Mode and Daily Mode are mutually exclusive.
* Boot Mode shall disable schedule controls.
* Boot Mode shall generate an @reboot schedule.

### Daily Mode

* Daily Mode shall disable month selection.
* Daily Mode shall disable day selection.
* Daily Mode shall disable weekday selection.

### Schedule Construction

* Fully selected groups shall serialize as "*".
* Generated schedules shall remain compatible with Linux cron.
* Generated entries shall be representable by CronEntry.

---

## 9. Examples

### Daily Backup Task

Configuration:

```text
Command: /usr/local/bin/backup.sh
Daily: Enabled
```

Result:

```text
0 0 * * * /usr/local/binbin/startup.sh
```

### Every Fifteen Minutes

Configuration:

```text
Minute Preset: Every 15 Minutes
```

Result:

```text
*/15 * * * *
```

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [CronEntry.md](CronEntry.md)
* [CronTableWidget.md](CronTableWidget.md)
* [CronView.md](../../views/docs/CronView.md)
* [CronManager.md](../../logic/docs/CronManager.md)