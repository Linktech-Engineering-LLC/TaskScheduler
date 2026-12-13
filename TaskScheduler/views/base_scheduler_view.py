# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-08
 Modified: 2026-12-13
File: TaskScheduler/views/base_scheduler_view.py
Version: 1.0.0
Description: Common scheduler view infrastructure.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..cron import CronEntry
from ..environment import EnvironmentVariable
from ..systemd import SystemdTask
from ..ui.widgets import SchedulerPanel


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
        self.cron_rows: list[CronEntry] = []
        self.environment_rows: list[EnvironmentVariable] = []
        self.systemd_rows: list[SystemdTask] = [] 

        self._build_ui()
        self._wire_common_signals()
        self.btn_transfer.setVisible(
            self.show_transfer_button()
        )

    # ============================================================
    # UI Construction
    # ============================================================
    def _build_ui(self) -> None:
        self.main_layout = QVBoxLayout(self)

        self.panel_splitter = QSplitter(
            Qt.Vertical
        )

        for panel in self.create_panels():
            self.panel_splitter.addWidget(
                panel
            )

        self.main_layout.addWidget(
            self.panel_splitter,
            1
        )

        self.main_layout.addWidget(
            self.create_actions_group()
        )

    # ============================================================
    # Shared Button Groups
    # ============================================================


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

        if self.show_transfer_button():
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

    def show_transfer_button(
        self,
    ) -> bool:
        return True

    def create_secondary_group(
        self,
    ) -> QWidget | None:
        return None
    def use_default_layout(self) -> bool:
        return True
    def create_scheduler_panel(
        self,
        title: str,
        widget: QWidget,
        show_run: bool = True,
    ) -> SchedulerPanel:
        return SchedulerPanel(
            title,
            widget,
            show_run
        )
    def create_panels(
        self,
    ) -> list[SchedulerPanel]:
        raise NotImplementedError
