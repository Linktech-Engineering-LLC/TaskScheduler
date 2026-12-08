# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-08
 Modified: 2026-12-08
File: TaskScheduler/views/base_scheduler_view.py
Version: 1.0.0
Description: Common scheduler view infrastructure.
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class BaseSchedulerView(QWidget):
    """
    Base class for all scheduler views.

    Layout:

        Scheduler-Specific Section
        Scheduled Tasks
        Actions

    Derived classes provide:

        * Scheduler-specific widget
        * Scheduler-specific buttons
        * Scheduler-specific task table
        * CRUD implementations
    """

    dirtyChanged = Signal(bool)

    saveRequested = Signal()
    reloadRequested = Signal()
    transferRequested = Signal()
    previousRequested = Signal()
    runRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.scheduler_dirty = False

        self._build_ui()
        self._wire_common_signals()

    # ============================================================
    # UI Construction
    # ============================================================

    def _build_ui(self) -> None:

        self.main_layout = QVBoxLayout(self)

        #
        # Scheduler-Specific Section
        #

        scheduler_group = QGroupBox(
            self.scheduler_group_title()
        )

        scheduler_layout = QVBoxLayout(
            scheduler_group
        )

        self.scheduler_widget = (
            self.create_scheduler_widget()
        )

        scheduler_layout.addWidget(
            self.scheduler_widget
        )

        scheduler_buttons = (
            self.create_scheduler_buttons()
        )

        if scheduler_buttons is not None:
            scheduler_layout.addLayout(
                scheduler_buttons
            )

        self.main_layout.addWidget(
            scheduler_group,
            0
        )

        #
        # Scheduled Tasks
        #

        tasks_group = QGroupBox(
            "Scheduled Tasks"
        )

        tasks_layout = QVBoxLayout(
            tasks_group
        )

        self.task_table = (
            self.create_task_table()
        )

        tasks_layout.addWidget(
            self.task_table
        )

        tasks_layout.addLayout(
            self.create_task_buttons()
        )

        self.main_layout.addWidget(
            tasks_group,
            1
        )

        #
        # Actions
        #

        self.main_layout.addWidget(
            self.create_actions_group()
        )

    # ============================================================
    # Shared Button Groups
    # ============================================================

    def create_task_buttons(
        self,
    ) -> QHBoxLayout:

        layout = QHBoxLayout()

        self.btn_add_task = QPushButton("Add")
        self.btn_edit_task = QPushButton("Edit")
        self.btn_delete_task = QPushButton("Delete")
        self.btn_run_task = QPushButton("Run")
        self.btn_toggle_task = QPushButton("Toggle")

        layout.addWidget(
            self.btn_add_task
        )

        layout.addWidget(
            self.btn_edit_task
        )

        layout.addWidget(
            self.btn_delete_task
        )

        layout.addWidget(
            self.btn_run_task
        )

        layout.addStretch()

        layout.addWidget(
            self.btn_toggle_task
        )
        self.btn_add_task.setEnabled(True)
        self.btn_add_task.setToolTip("Add a new Scheduled Task")
        self.btn_edit_task.setToolTip("Edit the Current Scheduled Task")
        self.btn_delete_task.setToolTip("Remove the selected Scheduled Task")
        self.btn_toggle_task.setToolTip("Toggle the Scheduled Task Status (Enable/Disable)")
        self.btn_run_task.setToolTip("Execute the selected command")

        return layout

    def create_actions_group(
        self,
    ) -> QGroupBox:

        actions_group = QGroupBox(
            "Actions"
        )

        layout = QHBoxLayout(
            actions_group
        )

        self.btn_transfer = QPushButton(
            "Transfer"
        )

        self.btn_save = QPushButton(
            "&Save"
        )

        self.btn_reload = QPushButton(
            "Re&load"
        )

        self.btn_previous = QPushButton(
            "&Previous"
        )

        layout.addStretch()

        layout.addWidget(
            self.btn_transfer
        )

        layout.addWidget(
            self.btn_save
        )

        layout.addWidget(
            self.btn_reload
        )

        layout.addWidget(
            self.btn_previous
        )

        layout.addStretch()
        self.btn_transfer.setToolTip("Transfer Compatible Scheduled Task")
        self.btn_save.setToolTip("Save the current scheduler configuration")
        self.btn_reload.setToolTip("Reload the current Schedule")
        self.btn_previous.setToolTip("Browse to Previous Schedule in History")
        return actions_group

    # ============================================================
    # Common Signals
    # ============================================================

    def _wire_common_signals(self):

        self.btn_save.clicked.connect(
            self.saveRequested.emit
        )

        self.btn_reload.clicked.connect(
            self.reloadRequested.emit
        )

        self.btn_previous.clicked.connect(
            self.previousRequested.emit
        )

        self.btn_run_task.clicked.connect(
            self.runRequested.emit
        )

    # ============================================================
    # Shared State
    # ============================================================

    def set_dirty(
        self,
        dirty: bool,
    ) -> None:

        self.scheduler_dirty = dirty

        self.btn_save.setEnabled(
            dirty
        )

        self.dirtyChanged.emit(
            dirty
        )

    # ============================================================
    # Derived Class Hooks
    # ============================================================

    def scheduler_group_title(
        self,
    ) -> str:
        """
        Environment Variables,
        Systemd Configuration, etc.
        """
        raise NotImplementedError

    def create_scheduler_widget(
        self,
    ) -> QWidget:
        """
        Scheduler-specific table/widget.
        """
        raise NotImplementedError

    def create_scheduler_buttons(
        self,
    ) -> QHBoxLayout | None:
        """
        Buttons for scheduler section.

        Cron:
            Add/Edit/Delete Env

        Systemd:
            Add/Edit/Delete Timer
        """

    def create_task_table(
        self,
    ) -> QWidget:
        """
        CronTableWidget,
        SystemdTableWidget, etc.
        """
        raise NotImplementedError

    def update_task_buttons(
        self,
    ) -> None:
        pass