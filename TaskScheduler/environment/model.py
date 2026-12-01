# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-30
 Modified: 2026-11-22
 File: taskscheduler/environment/model.py
 Version: 1.0.0
 Description: Description of this module
"""

from dataclasses import dataclass
from enum import Enum

from .raw import Source


class Status(Enum):
    INHERITED = "inherited"
    DEFINED = "defined"
    OVERRIDDEN = "overridden"
    SHADOWED = "shadowed"
    MASKED = "masked"
    DEFAULT = "default"
    INVALID = "invalid"


@dataclass
class ResolvedEnvEntry:
    variable: str
    value: str
    status: Status
    source: Source
    comment: str | None = None
    diagnostics: list["DiagnosticEntry"] | None = None


@dataclass
class DiagnosticEntry:
    source: Source
    location: str | None
    value: str
    status: Status
    comment: str | None = None

@dataclass
class EnvironmentVariable:
    name: str
    value: str

    comment: str = ""
    enabled: bool = True

    def crontab_line(self) -> str:
        """
        Return environment variable
        representation for a crontab.
        """

        line = (
            f"{self.name}"
            f"={self.value}"
        )

        if not self.enabled:
            return f"#\\{line}"

        return line