# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-10-01
 Modified: 2026-12-09
 File: taskscheduler/systemd/gui/systemd_tasks_window.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME

from ..discovery import discover_systemd_tasks
from ..systemd_table import SystemdTableWidget


class SystemdTasksWindow(
    QWidget,
    QtLoggerMixin,
):
    def __init__(
        self,
        parent=None,
        config: dict | None = None,
        logctx: dict | None = None,
    ):
        super().__init__(parent)

        self._init_logger(
            logctx,
            "SYSTEMD",
            PROJECTNAME,
        )

        self.config = config or {}

        self.setWindowTitle(
            "Systemd Tasks"
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        layout = QVBoxLayout(self)

        header = QLabel(
            "<b>Systemd Tasks</b>"
        )

        header.setTextFormat(
            Qt.TextFormat.RichText
        )

        layout.addWidget(header)

        self.table = SystemdTableWidget(
            config=self.config,
            logctx=logctx,
        )

        layout.addWidget(self.table)

        self.reload()

    def reload(self):
        tasks = discover_systemd_tasks(
            user=True,
            logger=self.logger,
        )

        self.table.populate(tasks)