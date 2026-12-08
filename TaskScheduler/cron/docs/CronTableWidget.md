# CronTableWidget

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** PySide6, CronEntry, PythonTools  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. #1-overview
2. #2-purpose
3. #3-architecture
4. #4-table-layout
5. #5-data-population
6. #6-selection-management
7. #7-dependencies
8. #8-invariants
9. #9-examples
10. #10-documentation

---

## 1. Overview

The `CronTableWidget` provides the primary display surface for scheduled tasks within the TaskScheduler Cron subsystem.

The widget presents `CronEntry` objects in a tabular format and provides row selection functionality for editing, deletion, execution, and state management operations.

The widget is responsible only for presentation and selection. Business logic remains within `CronManager` and `CronView`.

---

## 2. Purpose

The purpose of the widget is to:

* Display scheduled tasks
* Present task status information
* Provide row selection support
* Support editing workflows
* Support task execution workflows
* Maintain separation between presentation and business logic

The widget shall not perform cron management operations directly.

---

## 3. Architecture

The widget follows a simple presentation architecture.

```text
CronManager
    ↓
CronView
    ↓
CronTableWidget
    ↓
User Selection
```

The table receives populated `CronEntry` objects from higher-level components and renders them for user interaction.

---

## 4. Table Layout

The table displays the following information for each scheduled task.

| Column | Contents |
|----------|----------|
| Schedule | Cron schedule expression |
| Command | Command to execute |
| Status | Enabled or Disabled |
| Comment | Task description |

### Schedule Column

The schedule column displays the result of:

```python
CronEntry.schedule_string()
```

Examples:

```text
0 12 * * *
```

```text
@reboot
```

### Command Column

Displays the configured command.

Example:

```text
/usr/local/bin/backup.sh
```

### Status Column

Displays a user-friendly state label.

Values are obtained from the application configuration.

Examples:

```text
enabled
disabled
```

### Comment Column

Displays the user-provided task description.

---

## 5. Data Population

The widget is populated through:

```python
populate(rows)
```

The method receives a collection of `CronEntry` objects and converts each object into table rows.

Population includes:

* Schedule
* Command
* Status
* Comment

The widget does not modify the supplied data.

### Population Flow

```text
CronEntry Collection
    ↓
populate()
    ↓
QTableWidget Rows
    ↓
Display
```

---

## 6. Selection Management

The widget provides row-based selection support.

### selected_row()

```python
selected_row() -> int
```

Returns:

* Selected row index
* `-1` when no selection exists

This method is used by:

* Edit operations
* Delete operations
* Toggle operations
* Execute operations

### Selection Flow

```text
User Selects Row
    ↓
selected_row()
    ↓
Caller Determines Action
```

The widget does not decide what action occurs after a selection is made.

---

## 7. Dependencies

### TaskScheduler Components

* CronEntry
* Table helper functions

### PythonTools Components

* QtLoggerMixin

### Qt Components

* QTableWidget
* QTableWidgetItem

The widget relies on helper functions for structure and behavior configuration.

```python
apply_cron_table_structure()
```

```python
apply_cron_table_behavior()
```

---

## 8. Invariants

The following invariants shall always remain true.

### Display

* Every displayed row shall represent a CronEntry.
* The schedule column shall display `schedule_string()`.
* The status column shall display the configured labels.

### Selection

* Selection shall occur at the row level.
* No selection shall return `-1`.
* Selection shall not modify data.

### Separation of Concerns

* The widget shall not execute cron jobs.
* The widget shall not save cron jobs.
* The widget shall not install crontabs.
* The widget shall remain a presentation component.

---

## 9. Examples

### Enabled Task

```text
Schedule   0 2 * * *
Command    /usr/local/bin/backup.sh
Status     enabled
Comment    Nightly Backup
```

### Disabled Task

```text
Schedule   */15 * * * *
Command    /usr/local/bin/report.sh
Status     disabled
Comment    Reporting Task
```

### Boot Task

```text
Schedule   @reboot
Command    /usr/local/bin/startup.sh
Status     enabled
Comment    Startup Task
```

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [CronEntry.md](CronEntry.md)
* [CronJobEditor.md](CronJobEditor.md)
* [CronView.md](../../views/docs/CronView.md)
* [CronManager.md](../../logic/docs/CronManager.md)
