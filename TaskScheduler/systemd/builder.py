# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-10-05
 Modified: 2026-12-25
 File: taskscheduler/systemd/builder.py
 Version: 1.0.0
 Description: Description of this module
"""

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QVBoxLayout,
)

from ..ui.widgets.schedule_editor import ScheduleEditorWidget
from .directive_policy import SUPPORTED_DIRECTIVES
from .models import (
    MONOTONIC_KEYS,
    ParsedUnitFile,
    ParsedUnitSection,
    SystemdServiceUnit,
    SystemdTimerUnit,
)


class ScheduleBuilderDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Schedule Builder")
        self.resize(750, 600)

        layout = QVBoxLayout(self)

        self.schedule_editor = ScheduleEditorWidget(self)
        layout.addWidget(self.schedule_editor)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def get_schedule(self):
        return self.schedule_editor.get_schedule()

    def set_schedule(self, schedule):
        self.schedule_editor.set_schedule(schedule)
        
def build_timer_unit(
    name: str,
    parsed: ParsedUnitFile,
    merged_timer: ParsedUnitSection,
) -> SystemdTimerUnit:
    """Build a timer model from merged systemd unit configuration."""

    unit = SystemdTimerUnit(
        name=name,
        fragment_path=parsed.path,
    )

    # ------------------------------------------------------------
    # Unit metadata
    # ------------------------------------------------------------
    unit_section = parsed.sections.get("Unit")

    if unit_section:
        unit.description = unit_section.entries.get(
            "Description", [None]
        )[0]

    # ------------------------------------------------------------
    # Calendar scheduling
    # ------------------------------------------------------------
    unit.on_calendar = merged_timer.entries.get(
        "OnCalendar", []
    ).copy()

    # ------------------------------------------------------------
    # Monotonic scheduling
    # ------------------------------------------------------------
    unit.monotonic = {
        key: merged_timer.entries[key][0]
        for key in MONOTONIC_KEYS
        if merged_timer.entries.get(key)
    }

    # ------------------------------------------------------------
    # Timer options
    # ------------------------------------------------------------
    unit.accuracy_sec = merged_timer.entries.get(
        "AccuracySec", [None]
    )[0]

    unit.randomized_delay_sec = merged_timer.entries.get(
        "RandomizedDelaySec", [None]
    )[0]

    unit.randomized_offset_sec = merged_timer.entries.get(
        "RandomizedOffsetSec", [None]
    )[0]

    def optional_bool(key: str) -> bool | None:
        values = merged_timer.entries.get(key)

        if not values:
            return None

        return values[0].strip().lower() in (
            "yes", "true", "1", "on"
        )

    unit.persistent = optional_bool("Persistent") or False
    unit.fixed_random_delay = (
        optional_bool("FixedRandomDelay") or False
    )
    unit.on_clock_change = (
        optional_bool("OnClockChange") or False
    )
    unit.on_timezone_change = (
        optional_bool("OnTimezoneChange") or False
    )
    unit.wake_system = optional_bool("WakeSystem") or False

    unit.remain_after_elapse = optional_bool(
        "RemainAfterElapse"
    )

    # ------------------------------------------------------------
    # Activated unit
    # ------------------------------------------------------------
    unit.unit = merged_timer.entries.get(
        "Unit", [None]
    )[0]

    # ------------------------------------------------------------
    # Preserve unsupported directives
    # ------------------------------------------------------------
    supported = {
        "OnCalendar",
        *MONOTONIC_KEYS,
        "AccuracySec",
        "RandomizedDelaySec",
        "RandomizedOffsetSec",
        "Persistent",
        "FixedRandomDelay",
        "OnClockChange",
        "OnTimezoneChange",
        "WakeSystem",
        "RemainAfterElapse",
        "Unit",
    }

    for directive, values in merged_timer.entries.items():
        if directive not in supported:
            unit.unsupported_directives[
                f"Timer.{directive}"
            ] = values.copy()

    return unit

def build_service_unit(
    name: str, parsed: ParsedUnitFile, merged_service: ParsedUnitSection
) -> SystemdServiceUnit:
    svc = SystemdServiceUnit(name=name, fragment_path=parsed.path)

    unit_section = parsed.sections.get("Unit")
    service_section = merged_service  # <-- use merged section

    # Description from [Unit]
    if unit_section:
        svc.description = unit_section.entries.get("Description", [None])[0]

    # ExecStart
    if service_section:
        svc.exec_start = service_section.entries.get("ExecStart", [])

        # WorkingDirectory
        wd = service_section.entries.get("WorkingDirectory", [None])[0]
        svc.working_directory = Path(wd) if wd else None

        # Type
        svc.type = service_section.entries.get("Type", [None])[0]

        # User / Group
        svc.user = service_section.entries.get("User", [None])[0]
        svc.group = service_section.entries.get("Group", [None])[0]

        # Resource management
        nice = service_section.entries.get("Nice", [None])[0]
        cpu_weight = service_section.entries.get("CPUWeight", [None])[0]
        io_weight = service_section.entries.get("IOWeight", [None])[0]

        svc.nice = int(nice) if nice is not None else None
        svc.cpu_weight = (
            int(cpu_weight) if cpu_weight is not None else None
        )
        svc.io_weight = (
            int(io_weight) if io_weight is not None else None
        )

        svc.memory_max = service_section.entries.get(
            "MemoryMax", [None]
        )[0]

        # ------------------------------------------------------------
        # Service execution options
        # ------------------------------------------------------------

        svc.restart = service_section.entries.get(
            "Restart", [None]
        )[0]

        svc.restart_sec = service_section.entries.get(
            "RestartSec", [None]
        )[0]

        svc.timeout_start_sec = service_section.entries.get(
            "TimeoutStartSec", [None]
        )[0]

        svc.runtime_max_sec = service_section.entries.get(
            "RuntimeMaxSec", [None]
        )[0]

        # ------------------------------------------------------------
        # Output handling
        # ------------------------------------------------------------

        svc.standard_output = service_section.entries.get(
            "StandardOutput", [None]
        )[0]

        svc.standard_error = service_section.entries.get(
            "StandardError", [None]
        )[0]

        # ------------------------------------------------------------
        # Additional execution commands
        # ------------------------------------------------------------

        svc.exec_start_pre = service_section.entries.get(
            "ExecStartPre", []
        ).copy()

        svc.exec_start_post = service_section.entries.get(
            "ExecStartPost", []
        ).copy()

        # Environment variables
        for env in service_section.entries.get("Environment", []):
            if "=" in env:
                key, val = env.split("=", 1)
                svc.environment[key.strip()] = val.strip().strip('"')

    # Preserve unsupported directives from [Service] and [Unit].
    for section_name, section in (
        ("Service", service_section),
        ("Unit", unit_section),
    ):
        if section is None:
            continue

        allowed = SUPPORTED_DIRECTIVES.get(
            section_name,
            frozenset(),
        )

        for directive, values in section.entries.items():
            if directive not in allowed:
                svc.unsupported_directives[
                    f"{section_name}.{directive}"
                ] = values.copy()
    
    return svc

def merge_unit_sections(
    base: ParsedUnitSection,
    dropins: list[ParsedUnitFile],
) -> ParsedUnitSection:
    """
    Merge a base unit section with matching drop-in sections.

    Drop-in values override existing directives.
    Comments are preserved.
    """

    merged = ParsedUnitSection(
        name=base.name,
        entries={
            key: values.copy()
            for key, values in base.entries.items()
        },
        comments_before=base.comments_before.copy(),
        comments_inline={
            key: values.copy()
            for key, values in base.comments_inline.items()
        },
    )

    for dropin in dropins:
        section = dropin.sections.get(base.name)

        if section is None:
            continue

        for key, values in section.entries.items():
            merged.entries[key] = values.copy()

        merged.comments_before.extend(
            section.comments_before
        )

        for key, comments in section.comments_inline.items():
            merged.comments_inline.setdefault(
                key,
                [],
            ).extend(comments)

    return merged

def parse_systemd_unit(path: Path) -> ParsedUnitFile:
    sections: dict[str, ParsedUnitSection] = {}
    file_comments: list[str] = []

    current_section: ParsedUnitSection | None = None
    pending_comments: list[str] = []

    for raw in path.read_text().splitlines():
        line = raw.strip()

        # Comment line
        if line.startswith("#"):
            pending_comments.append(line)
            continue

        # Section header
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1].strip()
            current_section = ParsedUnitSection(
                name=name,
                entries={},
                comments_before=pending_comments.copy(),
                comments_inline={},
            )
            sections[name] = current_section
            pending_comments.clear()
            continue

        # Key/value entry
        if "=" in line and current_section:
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            current_section.entries.setdefault(key, []).append(value)

            if pending_comments:
                current_section.comments_inline.setdefault(key, []).extend(
                    pending_comments
                )
                pending_comments.clear()

            continue

        # Non-comment, non-section, non-entry lines
        if pending_comments:
            file_comments.extend(pending_comments)
            pending_comments.clear()

    return ParsedUnitFile(path=path, sections=sections, file_comments=file_comments)


def parse_dropins(paths: list[Path], logger=None) -> list[ParsedUnitFile]:
    parsed = []
    for p in paths:
        try:
            parsed.append(parse_systemd_unit(p))
        except Exception as e:
            if logger:
                logger.error(f"Failed to parse drop-in {p}: {e}")
    return parsed

def merge_file_comments(
    base: ParsedUnitFile, dropins: list[ParsedUnitFile]
) -> list[str]:
    comments = base.file_comments.copy()
    for d in dropins:
        comments.extend(d.file_comments)
    return comments
