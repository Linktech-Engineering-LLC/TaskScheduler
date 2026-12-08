# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-08
 File: timerdeck/logic/systemd_manager.py
 Version: 1.0.0
 Description: Description of this module
"""

from pathlib import Path

from PythonTools.log_helpers import log_call
from PythonTools.sessions import BaseSession

from TaskScheduler import PROJECTNAME

from ..models import ExecutionScope
from ..systemd import (
    SystemdScheduleDescriptor,
    SystemdServiceUnit,
    SystemdTask,
    SystemdTimerUnit,
)


class SystemdManager:
    def __init__(self, logctx: dict | None = None):
        # Default scope is personal (user-level systemd)
        self.active_scope: ExecutionScope | None = None
        self.logctx = logctx
        self.logfactory = None
        if logctx:
            self.logfactory = logctx.get("factory")
        if self.logfactory:
            self.logger = self.logfactory.get_logger("SYSTEMD")
        else:
            # Fallback logger: avoids crashes in test mode
            import logging

            self.logger = logging.getLogger(f"{PROJECTNAME}.SYSTEMD")
            self.logger.addHandler(logging.NullHandler())

    def set_scope(self, scope: ExecutionScope) -> ExecutionScope:
        """Set the active systemd scope."""
        if scope.scope not in ("user", "system"):
            scope.scope = "system"

        self.active_scope = scope
        return scope

    def get_scope(self) -> ExecutionScope | None:
        """Return the current systemd scope."""
        return self.active_scope

    # Placeholder for future systemd timer loading
    @log_call
    def load_timers(self, session: BaseSession, scope: ExecutionScope):

        # user=True means use --user
        if scope.scope == "user":
            cmd = "systemctl --user list-timers --all"
        else:
            cmd = "systemctl list-timers --all"

        result = session.run_command(cmd)
        return self._parse_timers(result.stdout)

    @log_call
    def _parse_timers(
        self,
        output: str,
    ) -> list[SystemdTask]:

        lines = [
            l.strip()
            for l in output.splitlines()
            if l.strip()
            and not l.startswith("NEXT")
            and not l.startswith("—")
        ]

        tasks: list[SystemdTask] = []

        for line in lines:

            if "timers listed" in line.lower():
                continue

            parts = line.split()

            unit = parts[-2]
            activates = parts[-1]

            timing = parts[:-2]

            next_run = " ".join(timing[0:4])
            last_run = " ".join(timing[5:9])

            timer = SystemdTimerUnit(
                name=unit,
                fragment_path=Path(),
                unit=activates,
                next_run=next_run,
                last_run=last_run,
            )

            service = SystemdServiceUnit(
                name=activates,
                fragment_path=Path(),
            )

            schedule = SystemdScheduleDescriptor(
                calendar=[],
                calendar_comments=[],
                monotonic={},
                monotonic_comments=[],
                accuracy_sec=None,
                randomized_delay_sec=None,
                persistent=False,
                unit_state="enabled",
                load_state="active",
                fragment_path=Path(),
                dropins=[],
                source_path=None,
                generated_by=None,
                comments=[],
                timer_section_comments=[],
                schedule_comments={},
            )

            tasks.append(
                SystemdTask(
                    timer=timer,
                    service=service,
                    schedule=schedule,
                )
            )

        return tasks
