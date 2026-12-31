# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-20
 File: timerdeck/logic/systemd_manager.py
 Version: 1.0.0
 Description: Description of this module
"""

import shlex

from PythonTools.filesystems import ArchiveEntry, ArchiveManager
from PythonTools.log_helpers import log_call
from PythonTools.sessions import BaseSession

from TaskScheduler import PROJECTNAME

from ..models import ExecutionScope
from ..systemd import (
    SystemdTask,
    discover_systemd_tasks,
)


class SystemdManager:
    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
    ):
        self.config = config or {}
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

        self.archive_manager = ArchiveManager(
            logctx=self.logctx
        )
        self.paths = self.config.get(
            "paths",
            {},
        )
        self.backup_root = self.paths.get(
            "backups"
        )
        self.backups = (
            self.config
            .get("backups", {})
            .get("systemd", {})
        )
        self.features = (
            self.config
            .get("features", {})
            .get("systemd", {})
        )

        self.temp_root = self.paths.get(
            "temp_root"
        )

        if not self.temp_root:

            raise ValueError(
                "paths.temp_root is not configured"
            )

    def set_scope(self, scope: ExecutionScope) -> ExecutionScope:
        """Set the active systemd scope."""
        if scope.scope not in ("user", "system"):
            scope.scope = "system"

        self.active_scope = scope
        return scope
    def get_cron_archives(self, user: str) -> bool:
        if not self.backup_root:
            return False

        return self.archive_manager.has_history(
            archive_root=self.backup_root,
            key=f"cron_{user}",
        )

    def get_systemd_archives(self, user: str) -> bool:
        if not self.backup_root:
            return False

        return self.archive_manager.has_history(
            archive_root=self.backup_root,
            key=f"systemd_{user}",
        )
    def get_scope(self) -> ExecutionScope | None:
        """Return the current systemd scope."""
        return self.active_scope

    # Placeholder for future systemd timer loading
    @log_call
    def load_timers(
        self,
        session: BaseSession,
        scope: ExecutionScope,
    ) -> list[SystemdTask]:

        user = scope.scope == "user"

        return discover_systemd_tasks(
            user=user,
            logger=self.logger,
        )
    def get_archives(
        self,
        user: str,
    ) -> list:

        if not self.backup_root:
            return []

        return self.archive_manager.get_history(
            archive_root=self.backup_root,
            key=f"systemd_{user}",
        )
    def load_archive(
        self,
        archive: ArchiveEntry,
    ) -> list[str]:
        """
        Load a line-oriented crontab archive.

        Structured archive content is not supported
        by this method.
        """

        lines = self.archive_manager.load_archive(archive)

        if not isinstance(lines, list):
            raise TypeError(
                "Expected line-oriented archive content."
            )

        return lines
    def validate_calendar(
        self,
        expressions: list[str],
        session: BaseSession,
    ) -> tuple[bool, str]:
        """
        Validate systemd calendar expressions and
        return upcoming execution information.
        """

        if not expressions:
            return False, "No calendar expressions specified."

        results = []
        valid = True

        for expression in expressions:

            command = (
                "systemd-analyze calendar "
                "--iterations=5 "
                f"{shlex.quote(expression)}"
            )

            try:
                result = session.run_command(command)

            except Exception as exc:
                valid = False
                results.append(
                    f"{expression}\nERROR: {exc}"
                )
                continue

            if result.returncode != 0:
                valid = False

            output = (
                result.stdout
                if result.returncode == 0
                else result.stderr or result.stdout
            )

            results.append(
                f"{expression}\n{output}"
            )

        return valid, "\n\n".join(results)
