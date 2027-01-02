# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-29
 Modified: 2027-01-02
 File: taskscheduler/cron_entry.py
 Version: 1.0.0
 Description: Description of this module
"""

from dataclasses import dataclass

from ..environment import EnvironmentVariable
from ..models import LoadedCollection


@dataclass
class CronEntry:
    minute: str
    hour: str
    dom: str
    month: str
    dow: str

    command: str
    comment: str = ""

    enabled: bool = True
    daily: bool = False
    boot: bool = False

    source: str = "user"

    def is_duplicate(self, other: "CronEntry") -> bool:
        """
        Determine whether two Cron entries represent
        the same scheduled command.

        Enabled state, comments, and source are ignored.
        """

        return (
            self.schedule_string() == other.schedule_string()
            and self.command == other.command
        )
    
    def schedule_string(self) -> str:
        """
        Return only the schedule portion.
        """

        if self.boot:
            return "@reboot"

        return (
            f"{self.minute} "
            f"{self.hour} "
            f"{self.dom} "
            f"{self.month} "
            f"{self.dow}"
        )

    def crontab_line(self) -> str:
        """
        Return full crontab line.
        """

        line = f"{self.schedule_string()} {self.command}"

        if not self.enabled:
            return f"#\\{line}"

        return line

    def validate(self) -> tuple[bool, str]:
        """
        Validate CronEntry contents.
        """

        if not self.command.strip():
            return False, "Command is required."

        if self.boot:
            return True, ""

        required = [
            ("minute", self.minute),
            ("hour", self.hour),
            ("day of month", self.dom),
            ("month", self.month),
            ("day of week", self.dow),
        ]

        for name, value in required:
            if not value:
                return False, f"{name} is required."

        return True, ""

    @classmethod
    def from_crontab_line(cls, line: str):
        """
        Parse a cron line into a CronEntry.
        """

        enabled = True

        line = line.rstrip()

        if line.startswith("#"):
            enabled = False

            for idx, ch in enumerate(line):
                if ch == "@" or ch == "*" or ch.isdigit():
                    line = line[idx:]
                    break

        if line.startswith("@reboot"):
            parts = line.split(maxsplit=1)

            return cls(
                minute="@reboot",
                hour="",
                dom="",
                month="",
                dow="",
                command=parts[1] if len(parts) > 1 else "",
                enabled=enabled,
                boot=True,
            )

        parts = line.split(maxsplit=5)

        return cls(
            minute=parts[0],
            hour=parts[1],
            dom=parts[2],
            month=parts[3],
            dow=parts[4],
            command=parts[5],
            enabled=enabled,
        )

@dataclass
class LoadedCrontab:
    raw_lines: list[str]
    tasks: LoadedCollection[CronEntry]
    environment: LoadedCollection[EnvironmentVariable]
@dataclass
class CronSource:
    session_id: str
    start_line: int
    end_line: int