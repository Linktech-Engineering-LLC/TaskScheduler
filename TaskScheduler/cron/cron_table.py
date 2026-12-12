# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-12
 File: taskscheduler/ui/widgets/cron_table.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME

from ..helpers import table


class CronTableWidget(QTableWidget, QtLoggerMixin):
    def __init__(
        self, 
        config: dict | None = None, 
        logctx: dict | None = None, 
        role: str = "editor"
        ):
        super().__init__()
        self._init_logger(logctx, "CRON", PROJECTNAME)
        self.config = config or {}

        # Apply structure + behavior via helpers
        cron_cfg = self.config.get("features", {}).get("cron", {})
        table.apply_table_structure(self, cron_cfg, role=role)

        self.logger.info("CronTableWidget Structure Initialized.")

    def populate(self, rows):
        labels = self.config.get(
            "status_labels", {"enabled": "enabled", "disabled": "disabled"}
        )

        self.setRowCount(len(rows))
        for i, t in enumerate(rows):
            self.setItem(i, 0, QTableWidgetItem(t.schedule_string()))
            self.setItem(i, 1, QTableWidgetItem(t.command))

            status = labels["enabled"] if t.enabled else labels["disabled"]
            self.setItem(i, 2, QTableWidgetItem(status))

            self.setItem(i, 3, QTableWidgetItem(t.comment))
    def selected_row(self) -> int:
        indexes = self.selectionModel().selectedRows()

        if not indexes:
            return -1

        return indexes[0].row()
