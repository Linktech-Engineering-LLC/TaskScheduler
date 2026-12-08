# CronEntry

**Suite:** TaskScheduler  
**Author:** Leon McClatchey, Linktech Engineering LLC  
**License:** MIT  
**Requires:** Python 3.12+  
**Last Updated:** 2026-12-06

---

## Table of Contents

1. [Overview](#1-overview)
2. [Purpose](#2-purpose)
3. [Data Model](#3-data-model)
4. [Scheduling Modes](#4-scheduling-modes)
5. [Public Methods](#5-public-methods)
6. [Supporting Classes](#6-supporting-classes)
7. [CronField Definitions](#7-cronfield-definitions)
8. [Invariants](#8-invariants)
9. [Examples](#9-examples)
10. [Documentation](#10-documentation)

---

## 1. Overview

The `CronEntry` module contains the core scheduling data structures used throughout the TaskScheduler Cron subsystem.

In addition to the primary `CronEntry` model, this module defines:

* Minute scheduling presets
* Cron field definitions
* Month definitions
* Weekday definitions
* User interface scheduling metadata

The module serves as the foundational representation of cron schedules used by editors, tables, managers, and serialization logic.

---

## 2. Purpose

The purpose of this module is to provide a single authoritative representation of a cron task.

Responsibilities include:

* Representing cron schedules
* Serializing tasks into crontab format
* Parsing crontab entries
* Validating task definitions
* Defining field metadata used by editor controls
* Providing common scheduling presets

---

## 3. Data Model

### CronEntry

```python
@dataclass
class CronEntry:
```

Represents a single cron task definition.

#### Schedule Fields

| Field | Description |
|---------|---------|
| minute | Minute expression |
| hour | Hour expression |
| dom | Day-of-month expression |
| month | Month expression |
| dow | Day-of-week expression |

#### Task Fields

| Field | Description |
|---------|---------|
| command | Command to execute |
| comment | User-visible description |

#### State Fields

| Field | Description |
|---------|---------|
| enabled | Indicates whether the task is enabled |
| daily | Indicates a daily schedule |
| boot | Indicates an @reboot schedule |
| source | Origin of the schedule |

---

## 4. Scheduling Modes

### Standard Schedule

Example:

```text
0 12 * * *
```

Stored as:

```python
CronEntry(
    minute="0",
    hour="12",
    dom="*",
    month="*",
    dow="*",
)
```

### Reboot Schedule

Exa*ple:

```text
@reboot /usr/local/b*n/myscript.sh
```

Stored as:

```*ython
CronEntry(
    minute="@rebo*t",
    boot=True
)
```

### Disab*ed Schedule

Example:

```text
#\0*12 * * * /usr/local/bin/task.sh
``*

Stored as:

```python
CronEntry(*    enabled=False
)
```

---

## 5* Public Methods

### schedule_stri*g()

```python
schedule_string() -* str
```

Returns only the schedul*ng portion of the cron expression.*
Example:

```text
0 12 * * *
```
*or

```text
@reboot
```

### cront*b_line()

```python
crontab_line()*-> str
```

Returns a fully serial*zed crontab entry suitable for ins*allation.

Example:

```text
0 12 * * * /usr/local/bin/task.sh
```

D*sabled tasks are emitted as:

```t*xt
#\0 12 * * * /usr/local/bin/tas*.sh
```

### validate()

```python*validate() -> tuple[bool, str]
```*
Performs basic validation.

Valid*tion includes:

* Command presence** Schedule field completeness
* Re*oot special handling

Returns:

``*python
(True, "")
```

or

```pyth*n
(False, "Validation message")
``*

### from_crontab_line()

```pyth*n
from_crontab_line(line)
```

Cre*tes a CronEntry from a crontab tex* line.

Supports:

* Standard entr*es
* Disabled entries
* Reboot ent*ies

---

## 6. Supporting Classes*
### MinutePreset

```python
@data*lass(frozen=True)
class MinutePres*t
```

Provides predefined minute *election patterns.

Examples inclu*e:

* Every Minute
* Every 2 Minut*s
* Every 5 Minutes
* Every 15 Min*tes
* Every 30 Minutes

### applie*()

```python
applies(minute: int)*-> bool
```

Determines whether a *inute belongs to a preset interval*

---

## 7. CronField Definitions*
### CronField

```python
@datacla*s(frozen=True)
class CronField
```*
Describes selectable scheduling f*elds presented within the Cron edi*or interface.

#### Properties

| *roperty | Description |
|---------*-|-------------|
| name | Display *ame |
| labels | User-visible labe*s |
| values | Cron values |
| col*mns | UI layout columns |
| button*width | Optional button width |
| *utton_height | Button height |
| e*panding | Expansion behavior |

##* Defined Fields

#### MINUTES

Def*nes minute selections from:

```te*t
0-59
```

#### HOURS

Defines ho*r selections from:

```text
0-23
`*`

#### DAYS

Defines day-of-month*selections from:

```text
1-31
```*
#### MONTHS

Defines month select*ons from:

```text
January * Decem*er
```

#### WEEKDAYS

Defines day*of-week selections from:

```text
*unday * Saturday
```

---

## 8. I*variants

The following invariants*shall always remain true.

### Cro*Entry

* Command strings shall not be empty.
* Reboot schedules shall use `boot=True`.
* Disabled schedules shall serialize using `#\`.
* Serialized output shall remain compatible with Linux cron.

### CronField

* Labels and values shall remain synchronized.
* UI definitions shall not contain duplicate values.

### MinutePreset

* Intervals shall remain non-negative.
* Interval zero shall represent custom selection mode.

---

## 9. Examples

### Daily Backup

```python
CronEntry(
    minute="0",
    hour="2",
    dom="*",
    month="*",
    dow="*",
    command="/usr/local/bin/backup.sh",
)
```

### Startup Script

```python
CronEntry(
    minute="@reboot",
    boot=True,
    command="/usr/localtask.sh",
    enabled=False,
)
```

---

## 10. Documentation

### 10.1 Navigation

* [README.md](../README.md)

### 10.2 Related Documents

* [CronEditor.md](CronJobEditor.md)
* [CronTable.md](CronTableWidget.md)
* [CronView.md](../../views/docs/CronView.md)
* [CronManager.md](../../logic/docs/CronManager.md)
* ExecutionScope.md