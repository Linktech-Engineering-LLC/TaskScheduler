# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-10-11
 Modified: 2026-12-09
 File: TaskScheduler/helpers/table.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidgetItem


def apply_table_structure(table, cfg: dict, columns: list[str] | None = None):
    columns = columns or cfg.get("columns", [])
    readonly = cfg.get("readonly", True)
    stretch_last = cfg.get("stretch_last", True)
    autosize = cfg.get("autosize", True)
    resize = cfg.get("resizeable", True)
    selection = cfg.get("dashboard", {}).get("selection", "none")    
    # Structure
    table.setColumnCount(len(columns))
    table.setHorizontalHeaderLabels(columns)

    # Edit behavior
    if readonly:
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
    else:
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.AllEditTriggers
        )

    # Selection behavior
    if selection == "none":
        table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )

    else:
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
    
    # Header behavior
    header = table.horizontalHeader()

    header.setStretchLastSection(
        stretch_last
    )

    if autosize:
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
    if resize:
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

def populate_row(
    table,
    row: int,
    columns: list[str],
    values: dict[str, str],
):
    for col, name in enumerate(columns):
        table.setItem(
            row,
            col,
            QTableWidgetItem(
                str(values.get(name, ""))
            )
        )