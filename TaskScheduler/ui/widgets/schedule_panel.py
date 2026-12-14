# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-12
 Modified: 2026-12-14
File: TaskScheduler/ui/widgets/scheduler_panel.py
Version: 1.0.0
Description: Generic scheduler management panel.
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SchedulerPanel(QGroupBox):
    """
    Reusable scheduler panel consisting of:

        Title
        Widget
        CRUD Buttons

    Used for:

        * Environment Variables
        * Cron Scheduled Tasks
        * Systemd Timers
    """

    addRequested = Signal()
    editRequested = Signal()
    deleteRequested = Signal()
    runRequested = Signal()
    toggleRequested = Signal()

    def __init__(
        self,
        title: str,
        widget: QWidget,
        show_run: bool = True,
        parent=None,
    ):
        super().__init__(title, parent)

        self._build_ui(
            widget,
            show_run,
        )
        self._show_run = show_run
        self._wire_signals()
        self.set_buttons_enabled(False)
        self.btn_add.setEnabled(True)

    def _build_ui(
        self,
        widget: QWidget,
        show_run: bool,
    ) -> None:

        layout = QVBoxLayout(self)

        #
        # Content Widget
        #
        layout.addWidget(widget)

        #
        # Button Row
        #
        button_layout = QHBoxLayout()

        self.btn_add = QPushButton("Add")
        self.btn_edit = QPushButton("Edit")
        self.btn_delete = QPushButton("Delete")
        self.btn_run = QPushButton("Run")
        self.btn_toggle = QPushButton("Toggle")

        button_layout.addWidget(
            self.btn_add
        )

        button_layout.addWidget(
            self.btn_edit
        )

        button_layout.addWidget(
            self.btn_delete
        )

        button_layout.addWidget(
            self.btn_run
        )
        self.btn_run.setVisible(show_run)

        button_layout.addStretch()

        button_layout.addWidget(
            self.btn_toggle
        )

        layout.addLayout(
            button_layout
        )

        #
        # Tooltips
        #
        self.btn_add.setToolTip(
            "Add a new entry"
        )

        self.btn_edit.setToolTip(
            "Edit the selected entry"
        )

        self.btn_delete.setToolTip(
            "Delete the selected entry"
        )

        self.btn_run.setToolTip(
            "Execute the selected entry"
        )

        self.btn_toggle.setToolTip(
            "Enable/Disable the selected entry"
        )

    def _wire_signals(self) -> None:

        self.btn_add.clicked.connect(
            self.addRequested.emit
        )

        self.btn_edit.clicked.connect(
            self.editRequested.emit
        )

        self.btn_delete.clicked.connect(
            self.deleteRequested.emit
        )

        self.btn_run.clicked.connect(
            self.runRequested.emit
        )

        self.btn_toggle.clicked.connect(
            self.toggleRequested.emit
        )

    def set_buttons_enabled(
        self,
        selected: bool,
    ) -> None:

        self.btn_edit.setEnabled(
            selected
        )

        self.btn_delete.setEnabled(
            selected
        )

        self.btn_toggle.setEnabled(
            selected
        )

        if self.btn_run.isVisible:
            self.btn_run.setEnabled(
                selected
            )
