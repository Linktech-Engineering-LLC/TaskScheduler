# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-04
 File: timerdeck/logic/systemd_manager.py
 Version: 1.0.0
 Description: Description of this module
"""

from PythonTools.log_helpers import log_call
from PythonTools.sessions import BaseSession

from TaskScheduler import PROJECTNAME

from ..models.scheduler_caps import ExecutionScope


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
    def _parse_timers(self, output: str):
        lines = [
            l.strip()
            for l in output.splitlines()
            if l.strip() and not l.startswith("NEXT") and not l.startswith("—")
        ]

        parsed = {}

        for line in lines:
            if "timers listed" in line.lower():
                continue
            parts = line.split()

            unit = parts[-2]
            activates = parts[-1]
            timing = parts[:-2]

            next_run = " ".join(timing[0:4])
            last_run = " ".join(timing[5:9])

            parsed[unit] = {
                "timer": unit,
                "service": activates,
                "next": next_run,
                "last": last_run,
                "status": "active",
            }

        return list(parsed.values())
