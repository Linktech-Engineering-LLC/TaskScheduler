# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-19
File: TaskScheduler/systemd/directive_policy.py
Version: 1.0.0
Description: Directive policy for systemd-to-cron conversion.
"""

from collections.abc import Mapping, Sequence

from .models import ParsedUnitFile

# Directives whose values can be checked by the converter.
# Being listed here does not automatically mean compatible.
SUPPORTED_DIRECTIVES: dict[str, frozenset[str]] = {
    "Unit": frozenset({
        "Description",
        "Documentation",
    }),
    "Service": frozenset({
        # Core configuration
        "Type",
        "ExecStart",
        "User",
        "Group",
        "WorkingDirectory",
        "Environment",

        # Service execution options
        "Restart",
        "RestartSec",
        "TimeoutStartSec",
        "RuntimeMaxSec",

        # Output handling
        "StandardOutput",
        "StandardError",

        # Resource management
        "Nice",
        "CPUWeight",
        "IOWeight",
        "MemoryMax",
    }),
    "Timer": frozenset({
        # Calendar scheduling
        "OnCalendar",

        # Monotonic scheduling
        "OnBootSec",
        "OnStartupSec",
        "OnActiveSec",
        "OnUnitActiveSec",
        "OnUnitInactiveSec",

        # Timer options
        "AccuracySec",
        "RandomizedDelaySec",
        "RandomizedOffsetSec",
        "Persistent",
        "FixedRandomDelay",
        "OnClockChange",
        "OnTimezoneChange",
        "WakeSystem",
        "RemainAfterElapse",

        # Activated unit
        "Unit",
    }),
    "Install": frozenset({
        "WantedBy",
    }),
}

def find_unsupported_directives(
    sections: Mapping[str, Mapping[str, Sequence[str]]],
    allowed: Mapping[str, frozenset[str]] = SUPPORTED_DIRECTIVES,
) -> list[str]:
    """
    Return directives outside the supported conversion policy.

    Unknown sections are rejected as well.
    """

    unsupported: list[str] = []

    for section_name, entries in sections.items():
        permitted = allowed.get(section_name, frozenset())

        for directive in entries:
            if directive not in permitted:
                unsupported.append(
                    f"[{section_name}] {directive}"
                )

    return sorted(unsupported)


def check_unit_directives(
    parsed: ParsedUnitFile,
    allowed: Mapping[str, frozenset[str]] = SUPPORTED_DIRECTIVES,
) -> list[str]:
    sections = {
        name: section.entries
        for name, section in parsed.sections.items()
    }

    return find_unsupported_directives(sections, allowed)