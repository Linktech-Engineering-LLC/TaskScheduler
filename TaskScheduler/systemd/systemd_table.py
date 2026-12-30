# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-30
 Modified: 2026-12-30
 File: TaskScheduler/systemd/systemd_table.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME

from ..helpers import table


class SystemdTableWidget(QTableWidget, QtLoggerMixin):
    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
    ):
        super().__init__()

        self._init_logger(
            logctx,
            "SYSTEMD",
            PROJECTNAME,
        )

        self.config = config or {}

        systemd_cfg = (
            self.config
            .get("features", {})
            .get("systemd", {})
        )

        table.apply_table_structure(
            self,
            systemd_cfg,
        )

        self.logger.info(
            "SystemdTableWidget Structure Initialized."
        )

    def populate(self, tasks):
        systemd_cfg = (
            self.config
            .get("features", {})
            .get("systemd", {})
        )

        labels = systemd_cfg.get(
            "status_labels",
            {
                "active": "active",
                "inactive": "inactive",
                "enabled": "enabled",
                "disabled": "disabled",
            },
        )

        columns = systemd_cfg.get(
            "columns",
            [],
        )

        self.setRowCount(len(tasks))

        for row, task in enumerate(tasks):

            values = {
                "Timer": task.timer.name,
                "Service": task.service.name,
                "Description": (
                    task.service.description
                    or ""
                ),
                "Enabled": (
                    labels["enabled"]
                    if task.enabled
                    else labels["disabled"]
                ),
                "Active": (
                    labels["active"]
                    if task.active
                    else labels["inactive"]
                ),
            }

            for col, column_name in enumerate(columns):
                self.setItem(
                    row,
                    col,
                    QTableWidgetItem(
                        str(
                            values.get(
                                column_name,
                                "",
                            )
                        )
                    ),
                )

    def selected_row(self) -> int:
        indexes = self.selectionModel().selectedRows()

        if not indexes:
            return -1

        return indexes[0].row()