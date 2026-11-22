# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-11-22
 File: timerdeck/logic/cron_manager.py
 Version: 1.0.0
 Description: Description of this module
"""
import getpass
import inspect

from PythonTools.gui import LoggerMixin

from TaskScheduler import PROJECTNAME

from ..cron import CronEntry
from ..environment import EnvironmentVariable


class CronManager(LoggerMixin):
    def __init__(self, config: dict | None = None, logctx: dict | None = None):
        self.config = config or {}
        self._init_logger(logctx, "CRONMANAGER", PROJECTNAME)
        self.finalize_logging_wrappers()
        self.logger.info("Initializing CronManager")

    def load_user_cron(self, user: str, session, needs_sudo=False):
        # Determine current user (local or remote)
        current_user = getattr(session, "username", getpass.getuser())

        # Build correct command (NO sudo here)
        cmd = "crontab -l" if user == current_user else f"crontab -u {user} -l"

        if self.logctx and self.logctx.get("level") == "DEBUG":
            fname = inspect.stack()[0].function
            self.logger.debug(f"{fname} command = {cmd}")

        # Run command — session decides sudo, not CronManager
        output = session.run(cmd, use_sudo=needs_sudo)

        # Parse cron lines
        cron_entries, environment_variables = self._parse_cron(output.msg)

        return cron_entries, environment_variables

    def _parse_cron(self, output: str):
        lines = [l.rstrip() for l in output.splitlines()]

        cron_entries = []
        environment_variables = []

        pending_comment = ""

        for line in lines:
            stripped = line.strip()

            if not stripped:
                continue

            enabled = True
            inline_comment = ""

            #
            # Disabled entity (#\)
            #
            if stripped.startswith("#\\"):
                enabled = False
                stripped = stripped[2:].lstrip()

            #
            # Regular comment
            #
            elif stripped.startswith("#"):
                body = stripped[1:].strip()

                pending_comment = (
                    f"{pending_comment} {body}".strip()
                    if pending_comment
                    else body
                )

                continue

            #
            # Inline comment
            #
            if "#" in stripped:
                stripped, inline_comment = stripped.split("#", 1)
                stripped = stripped.rstrip()
                inline_comment = inline_comment.strip()

            comment = inline_comment or pending_comment or ""

            #
            # Environment Variable
            #
            first_token = stripped.split(maxsplit=1)[0]

            if "=" in first_token:
                name, value = first_token.split("=", 1)

                environment_variables.append(
                    EnvironmentVariable(
                        name=name,
                        value=value,
                        comment=comment,
                        enabled=enabled,
                    )
                )

                pending_comment = ""
                continue

            #
            # @reboot
            #
            if stripped.startswith("@reboot"):
                parts = stripped.split(maxsplit=1)

                entry = CronEntry(
                    minute="@reboot",
                    hour="",
                    dom="",
                    month="",
                    dow="",
                    command=parts[1] if len(parts) > 1 else "",
                    comment=comment,
                    enabled=enabled,
                    source="user",
                )

                entry.boot = True

                cron_entries.append(entry)

                pending_comment = ""
                continue

            #
            # Standard cron entry
            #
            parts = stripped.split(maxsplit=5)

            if len(parts) != 6:
                self.logger.warning(
                    f"Skipping invalid cron line: {line}"
                )

                pending_comment = ""
                continue

            minute, hour, dom, month, dow, command = parts

            entry = CronEntry(
                minute=minute,
                hour=hour,
                dom=dom,
                month=month,
                dow=dow,
                command=command,
                comment=comment,
                enabled=enabled,
                source="user",
            )

            entry.daily = (
                entry.dom == "*"
                and entry.month == "*"
                and entry.dow == "*"
            )

            cron_entries.append(entry)

            pending_comment = ""

        return cron_entries, environment_variables
        
    def parse_schedule(self, schedule: str):
        """
        Convert a cron schedule string into a CronEntry object.
        Example: '*/5 * * * *' → CronEntry(minute='*/5', hour='*', dom='*', month='*', dow='*')
        """

        parts = schedule.split()

        if len(parts) < 5:
            raise ValueError(f"Invalid cron schedule: {schedule}")

        minute, hour, dom, month, dow = parts[:5]

        return CronEntry(
            minute=minute,
            hour=hour,
            dom=dom,
            month=month,
            dow=dow,
            command="",  # command will be filled in later
        )
