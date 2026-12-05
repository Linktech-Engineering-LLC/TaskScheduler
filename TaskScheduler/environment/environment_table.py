# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-11-22
 Modified: 2026-12-05
 File: taskscheduler/ui/widgets/environment_table.py
 Version: 1.0.0
 Description: Environment Variable Table Widget
"""

from PySide6.QtWidgets import QAbstractItemView, QTableWidget, QTableWidgetItem
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME


class EnvironmentTableWidget(QTableWidget, QtLoggerMixin):
    """
    Displays EnvironmentVariable objects.

    Columns:
        Name
        Value
        Status
        Comment
    """

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
    ):
        super().__init__()

        self._init_logger(logctx, "ENVIRONMENT", PROJECTNAME)

        self.config = config or {}

        self.setColumnCount(4)
        self.setHorizontalHeaderLabels(
            [
                "Name",
                "Value",
                "Status",
                "Comment",
            ]
        )

        self.verticalHeader().setVisible(False)

        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.setAlternatingRowColors(True)

        self.horizontalHeader().setStretchLastSection(True)

        self.logger.info(
            "EnvironmentTableWidget Structure Initialized."
        )

    def populate(self, rows):
        """
        Populate table from EnvironmentVariable objects.
        """

        labels = self.config.get(
            "status_labels",
            {
                "enabled": "enabled",
                "disabled": "disabled",
            },
        )

        self.setRowCount(len(rows))

        for row, variable in enumerate(rows):
            self.setItem(
                row,
                0,
                QTableWidgetItem(variable.name),
            )

            self.setItem(
                row,
                1,
                QTableWidgetItem(variable.value),
            )

            status = (
                labels["enabled"]
                if variable.enabled
                else labels["disabled"]
            )

            self.setItem(
                row,
                2,
                QTableWidgetItem(status),
            )

            self.setItem(
                row,
                3,
                QTableWidgetItem(variable.comment),
            )
        self.adjust_height()

    def selected_row(self) -> int:
        """
        Return selected table row or -1.
        """

        indexes = self.selectionModel().selectedRows()

        if not indexes:
            return -1

        return indexes[0].row()

    def selected_variable(self, rows):
        """
        Return selected EnvironmentVariable or None.
        """

        row = self.selected_row()

        if row < 0:
            return None

        if row >= len(rows):
            return None

        return rows[row]
    def adjust_height(self):
        header_height = self.horizontalHeader().height()

        row_height = self.verticalHeader().defaultSectionSize()

        rows = max(self.rowCount(), 3)  # minimum visible rows

        height = header_height + (row_height * rows) + 8

        self.setMinimumHeight(height)
        self.setMaximumHeight(height)
    