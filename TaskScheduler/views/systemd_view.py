# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-13
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import (
    QGroupBox,
    QVBoxLayout,
    QWidget,
)

from ..cron import CronTableWidget
from ..environment import EnvironmentTableWidget
from ..systemd import SystemdTableWidget
from .base_scheduler_view import BaseSchedulerView


class SystemdView(BaseSchedulerView):

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
        parent=None,
    ):
        self.config = config or {}
        self.logctx = logctx

        super().__init__(parent)
        self.environment_panel = self.create_scheduler_panel(
            title="Environment Variables",
            widget=self.environment_table,
            show_run=False,
        )

        self.cron_panel = self.create_scheduler_panel(
            title="Cron Scheduled Tasks",
            widget=self.cron_table,
        )

        self.systemd_panel = self.create_scheduler_panel(
            title="Systemd Timers",
            widget=self.systemd_table,
        )
        
    def scheduler_group_title(self) -> str:
        return "Environment Variables"

    def create_scheduler_widget(self) -> QWidget:
        return (
            EnvironmentTableWidget(
                config=self.config,
                logctx=self.logctx,
            )
        )

    def create_scheduler_buttons(self):
        return None

    def create_task_table(self) -> QWidget:
        return CronTableWidget(
            config=self.config,
            logctx=self.logctx,
        )

    def update_task_buttons(self) -> None:
        pass
    
    def show_transfer_button(self) -> bool:
        return True
    def create_secondary_group(
        self,
    ) -> QWidget:

        group = QGroupBox(
            "Systemd Timers"
        )

        layout = QVBoxLayout(group)

        self.systemd_table = (
            SystemdTableWidget(
                config=self.config,
                logctx=self.logctx,
            )
        )

        layout.addWidget(
            self.systemd_table
        )

        return group
    def create_panels(self):
        self.environment_table = (
            EnvironmentTableWidget(
                config=self.config,
                logctx=self.logctx,
            )
        )

        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=self.logctx,
        )
        self.systemd_table = SystemdTableWidget(
            config=self.config,
            logctx=self.logctx,
        )

        self.environment_panel = (
            self.create_scheduler_panel(
                "Environment Variables",
                self.environment_table,
                show_run=False,
            )
        )

        self.cron_panel = (
            self.create_scheduler_panel(
                "Cron Scheduled Tasks",
                self.cron_table,
            )
        )

        self.systemd_panel = (
            self.create_scheduler_panel(
                "Systemd Timers",
                self.systemd_table,
            )
        )

        return [
            self.environment_panel,
            self.cron_panel,
            self.systemd_panel,
        ]
    