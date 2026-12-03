# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-30
 Modified: 2026-12-03
 File: taskscheduler/environment/tablemodel.py
 Version: 1.0.0
 Description: Description of this module
"""

from __future__ import annotations

from typing import ClassVar
from PySide6.QtCore import (
    QAbstractTableModel,    
    QModelIndex,
    QPersistentModelIndex,
    Qt,
)
from PySide6.QtGui import QColor

from .model import ResolvedEnvEntry, Status


class EnvironmentTableModel(QAbstractTableModel):
    COLUMN_VARIABLE = 0
    COLUMN_VALUE = 1
    COLUMN_STATUS = 2
    COLUMN_SOURCE = 3
    COLUMN_COMMENT = 4

    HEADERS: ClassVar[list[str]] = [
        "Variable",
        "Value",
        "Status",
        "Source",
        "Comment",
    ]

    def __init__(self, entries: list[ResolvedEnvEntry], parent=None):
        super().__init__(parent)
        self.entries = entries

    # ------------------------------------------------------------
    # Required Qt model methods
    # ------------------------------------------------------------

    def rowCount(self, parent=None) -> int:
        parent = parent or QModelIndex()
        return len(self.entries)

    def columnCount(self, parent=None) -> int:
        parent = parent or QModelIndex()
        return len(self.HEADERS)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return None

    # ------------------------------------------------------------
    # Data retrieval
    # ------------------------------------------------------------

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ):
        if not index.isValid():
            return None

        entry = self.entries[index.row()]
        col = index.column()

        # --- Text display ---
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            if col == self.COLUMN_VARIABLE:
                return entry.variable
            elif col == self.COLUMN_VALUE:
                return entry.value
            elif col == self.COLUMN_STATUS:
                return entry.status.value
            elif col == self.COLUMN_SOURCE:
                return entry.source.name.lower()
            elif col == self.COLUMN_COMMENT:
                return entry.comment

        # --- Color coding for status ---
        if role == Qt.ItemDataRole.ForegroundRole and col == self.COLUMN_STATUS:
            if entry.status == Status.MASKED:
                return QColor("#c0392b")  # red
            if entry.status == Status.OVERRIDDEN:
                return QColor("#e67e22")  # orange
            if entry.status == Status.SHADOWED:
                return QColor("#7f8c8d")  # gray

        return None

    # ------------------------------------------------------------
    # Editing support
    # ------------------------------------------------------------

    def flags(
        self,
        index: QModelIndex | QPersistentModelIndex,
    ):        
        if not index.isValid():
            return Qt.ItemFlag.ItemIsEnabled

        if index.column() == self.COLUMN_COMMENT:
            return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable

        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

    def setData(
        self,
        index: QModelIndex | QPersistentModelIndex,
        value,
        role: int = Qt.ItemDataRole.EditRole,
    ):
        if role == Qt.ItemDataRole.EditRole and index.column() == self.COLUMN_COMMENT:
            self.entries[index.row()].comment = value
            self.dataChanged.emit(index, index)
            return True
        return False

    # ------------------------------------------------------------
    # Refresh model
    # ------------------------------------------------------------

    def update_entries(self, new_entries: list[ResolvedEnvEntry]):
        self.beginResetModel()
        self.entries = new_entries
        self.endResetModel()
