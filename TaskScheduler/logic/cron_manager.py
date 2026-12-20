# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-20
 File: timerdeck/logic/cron_manager.py
 Version: 1.0.0
 Description: Description of this module
"""
import getpass
import inspect
import os
import shlex
import tempfile
from pathlib import Path

from PythonTools.filesystems import ArchiveEntry, ArchiveManager
from PythonTools.gui import LoggerMixin
from PythonTools.sessions import BaseSession

from TaskScheduler import PROJECTNAME

from ..cron import CronEntry
from ..environment import EnvironmentVariable
from ..models import ExecutionScope


class CronManager(LoggerMixin):
    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
    ):
        self.config = config or {}

        self._init_logger(
            logctx,
            "CRONMANAGER",
            PROJECTNAME,
        )

        self.finalize_logging_wrappers()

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
            .get("cron", {})
        )

        self.features = (
            self.config
            .get("features", {})
            .get("cron", {})
        )

        self.temp_root = self.paths.get(
            "temp_root"
        )

        if not self.temp_root:

            raise ValueError(
                "paths.temp_root is not configured"
            )

    def _archive_crontab(
        self,
        user: str,
        lines: list[str],
    ) -> None:
        """
        Archive the current crontab.
        """

        backup_root = self.paths.get(
            "backups"
        )

        if not backup_root or not self.backups:
            return

        request = {
            "title": (
                f"Crontab Archive "
                f"({user})"
            ),
            "key": (
                f"cron_{user}"
            ),
            "backups": {
                "max_versions": self.backups.get(
                    "max_versions",
                    25,
                ),
                "compress": self.backups.get(
                    "compress",
                    True,
                ),
            },
            "path": backup_root,
            "source": PROJECTNAME,
            "username": user,
            "version": 1,
            "content": lines,
        }

        if self.archive_manager.should_archive(
            request
        ):
            self.archive_manager.archive(
                request
            )

            self.logger.info(
                f"Archived crontab for "
                f"{user}"
            )
    def _build_crontab_lines(
        self,
        cron_rows: list[CronEntry],
        environment_rows: list[EnvironmentVariable],
    ) -> list[str]:
        """
        Convert cron data into crontab lines.
        """

        lines: list[str] = []

        for variable in environment_rows:
            if variable.comment:
                lines.append(
                    f"# {variable.comment}"
                )
            lines.append(
                f"{variable.crontab_line()}"
            )

        if environment_rows:
            lines.append("")

        for entry in cron_rows:

            if entry.comment:
                lines.append(
                    f"# {entry.comment}"
                )

            lines.append(
                entry.crontab_line()
            )

            lines.append("")

        return lines

    def _create_temp_crontab_file(
        self,
    ) -> tuple[int, str]:

        temp_root = (
            Path(self.temp_root)
            .expanduser()
            .resolve()
        )

        temp_root.mkdir(
            parents=True,
            exist_ok=True,
        )

        return tempfile.mkstemp(
            prefix="taskscheduler_",
            suffix=".cron",
            dir=str(temp_root),
        )
    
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
    def get_cron_archives(self, user: str) -> bool:
        return self.archive_manager.has_history(
            self.backup_root,
            f"cron_{user}"
        )
    def get_run_command(
        self,
        entry: CronEntry,
    ) -> str:
        """
        Return the command associated with a cron entry.
        """

        command = entry.command.strip()

        if not command:
            raise ValueError(
                "Cron entry has no command."
            )

        return command

    def install_crontab(
        self,
        session: BaseSession,
        crontab_file: str,
    ) -> tuple[bool, str]:

        self.logger.info(
            f"Installing crontab from "
            f"{crontab_file}"
        )
        result = session.run_command(
            f"crontab {shlex.quote(crontab_file)}"
        )

        if result.returncode != 0:

            self.logger.error(
                f"Failed to install crontab: "
                f"{result.stderr}"
            )

            return (
                False,
                result.stderr,
            )

        self.logger.info(
            "Crontab installed successfully."
        )

        return (
            True,
            result.stdout,
        )
    def load_user_cron(
        self,
        user: str,
        session: BaseSession,
        needs_sudo: bool = False,
    ) -> tuple[
        list[CronEntry],
        list[EnvironmentVariable],
    ]:
    
        current_user = getattr(
            session,
            "username",
            getpass.getuser(),
        )

        cmd = (
            "crontab -l"
            if user == current_user
            else f"crontab -u {user} -l"
        )

        if (
            self.logctx
            and self.logctx.get("level") == "DEBUG"
        ):
            fname = inspect.stack()[0].function
            self.logger.debug(
                f"{fname} command = {cmd}"
            )

        output = session.run_command(
            cmd,
            use_sudo=needs_sudo,
        )

        #
        # User has no crontab.
        #
        if output.returncode != 0:

            stderr = (output.stderr or "").lower()
            if "no crontab for" in stderr:

                self.logger.info(
                    f"No crontab exists for "
                    f"{user}"
                )

                return [], []

            self.logger.error(
                f"Unable to load crontab "
                f"for {user}: "
                f"{output.stderr}"
            )

            return [], []

        cron_entries, environment_variables = (
            self._parse_cron(
                output.stdout
            )
        )

        return (
            cron_entries,
            environment_variables,
        )
            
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
    def save_crontab(
        self,
        scope: ExecutionScope,
        cron_rows: list[CronEntry],
        environment_rows: list[EnvironmentVariable],
        session: BaseSession,
    ) -> tuple[bool, str]:
        """
        Archive the current crontab and install
        the edited crontab.
        """

        #
        # Load current live crontab
        #
        if scope.scope == "user":

            current_rows, current_env = (
                self.load_user_cron(
                    user=scope.user,
                    session=session,
                    needs_sudo=scope.needs_sudo
                )
            )

        else:
            return (
                False,
                "System crontab saving is not yet implemented"
            )

        #
        # Serialize current live crontab
        #
        archive_lines = (
            self._build_crontab_lines(
                current_rows,
                current_env,
            )
        )

        #
        # Archive current state
        #
        if archive_lines:
            self._archive_crontab(
                user=scope.user,
                lines=archive_lines,
            )
        else:
            self.logger.info(
                f"No existing crontab for {scope.user}; "
                "skipping archive."
            )
        #
        # Write edited crontab
        #
        success, temp_file = (
            self.write_crontab_file(
                cron_rows,
                environment_rows,
            )
        )

        if not success:

            return (
                False,
                f"Failed to create temporary crontab: {temp_file}",
            )

        #
        # Install edited crontab
        #
        success, message = (
            self.install_crontab(
                session,
                temp_file,
            )
        )

        #
        # Cleanup temporary file
        #
        try:

            os.unlink(
                temp_file
            )

        except OSError:

            pass

        if not success:

            #
            # No rollback required because
            # crontab installation is atomic.
            #
            return (
                False,
                f"Install Failed: {message}",
            )

        return (
            True,
            "Crontab saved successfully.",
        )
        
    def write_crontab_file(
        self,
        cron_rows: list[CronEntry],
        environment_rows: list[EnvironmentVariable],
    ) -> tuple[bool, str]:

        lines = self._build_crontab_lines(
            cron_rows,
            environment_rows,
        )

        contents = (
            "\n".join(lines)
            + "\n"
        )


        fd, path = (
            self._create_temp_crontab_file()
        )

        try:

            with os.fdopen(
                fd,
                "w",
                encoding="utf-8",
            ) as handle:

                handle.write(
                    contents
                )

            self.logger.info(
                f"Temporary crontab written "
                f"to {path}"
            )

            return (
                True,
                path,
            )

        except Exception as exc:

            try:
                os.close(fd)
            except OSError:
                pass

            self.logger.error(
                f"Unable to write temporary "
                f"crontab: {exc}"
            )

            return (
                False,
                str(exc),
            )                
    def run_cron_entry(
        self,
        entry: CronEntry,
        session: BaseSession,
        scope: ExecutionScope,
    ) -> tuple[bool, str]:

        if not entry.command.strip():
            return False, "Cron entry has no command."

        self.logger.info(
            f"Executing cron entry: {entry.command}"
        )

        try:
            result = session.run_command(
                entry.command,
                use_sudo=scope.needs_sudo,
            )

            output = (
                result.stdout
                if result.stdout
                else result.stderr
            )

            return (
                result.returncode == 0,
                output,
            )

        except Exception as exc:
            self.logger.error(
                f"Failed to execute cron entry: {exc}"
            )

            return False, str(exc)
    def get_archives(
        self,
        user: str,
    ) -> list:
        """
        Return available crontab archives for a user.
        """

        backup_root = self.paths.get(
            "backups"
        )

        if not backup_root:
            return []

        return self.archive_manager.get_history(
            archive_root=backup_root,
            key=f"cron_{user}",
        )
    def load_archive(
        self,
        archive: ArchiveEntry,
    ) -> tuple[
        list[CronEntry],
        list[EnvironmentVariable],
    ]:
        """
        Load and parse a crontab archive.
        """

        lines = self.archive_manager.load_archive(
            archive
        )

        return self._parse_cron(
            "\n".join(lines)
        )
            