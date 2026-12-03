# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-10-01
 Modified: 2026-12-03
 File: taskscheduler/systemd/gui/systemd_tasks_window.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME

from ..discovery import discover_systemd_tasks


class SystemdTasksWindow(QWidget, QtLoggerMixin):
    def __init__(self, parent=None, logctx: dict | None = None):
        super().__init__(parent)
        self._init_logger(logctx, "SYSTEMD", PROJECTNAME)
        self.logger.info("SystemdTasksWindow Initialized.")

        self.setWindowTitle("Systemd Tasks")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)

        # Header
        header = QLabel("<b>Systemd Tasks</b>")
        header.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(header)

        # Table of tasks
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            [
                "Timer",
                "Service",
                "Command",
                "Next Run",
                "Last Run",
                "Status",
                "Comments",
            ]
        )
        layout.addWidget(self.table)

        # Load data
        self._populate_table()

    def _populate_table(self):
        tasks = discover_systemd_tasks(user=True, logger=self.logger)
        self.table.setRowCount(len(tasks))

        for row, task in enumerate(tasks):
            if self.logctx.get("level") == "DEBUG":
                self.logger.debug(f"_populate_table row={row}]=\ntask={task}")

            # Timer name only
            self.table.setItem(row, 0, QTableWidgetItem(task.timer.name))
            self.table.setItem(row, 1, QTableWidgetItem(task.service.name))
            self.table.setItem(row, 2, QTableWidgetItem(task.timer.next_run or "—"))
            self.table.setItem(row, 3, QTableWidgetItem(task.timer.last_run or "—"))
            self.table.setItem(
                row, 4, QTableWidgetItem(task.timer.description or "active")
            )
            self.table.setItem(
                row, 5, QTableWidgetItem(", ".join(task.schedule.comments))
            )
