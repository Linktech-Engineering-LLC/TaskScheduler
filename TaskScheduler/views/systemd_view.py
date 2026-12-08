# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-08
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import (
    QLabel,
    QWidget,
)

from ..systemd import SystemdTask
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
        self.systemd_rows: list[SystemdTask] = [] 
        
    def scheduler_group_title(self) -> str:
        return "Systemd Configuration"

    def create_scheduler_widget(self) -> QWidget:
        return QLabel(
            "Systemd scheduler not yet implemented"
        )

    def create_scheduler_buttons(self):
        return None

    def create_task_table(self) -> QWidget:
        return QLabel(
            "No systemd task table yet"
        )

    def update_task_buttons(self) -> None:
        pass