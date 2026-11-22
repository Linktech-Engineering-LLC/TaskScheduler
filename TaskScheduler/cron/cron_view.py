# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-11-22
 Modified: 2026-11-22
 File: TaskScheduler/ui/cron/cron_view.py
 Version: 1.0.0
 Description: Composite Cron View
"""

from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..environment.environment_table import EnvironmentTableWidget
from .cron_table import CronTableWidget


class CronView(QWidget):
    """
    Composite Cron UI consisting of:

        Environment Variables
        Scheduled Tasks

    MainWindow wires all signals and business logic.
    """

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
        parent=None,
    ):
        super().__init__(parent)

        self.config = config or {}

        main_layout = QVBoxLayout(self)

        #
        # Environment Variables
        #
        env_group = QGroupBox("Environment Variables")
        env_layout = QVBoxLayout(env_group)

        self.environment_table = EnvironmentTableWidget(
            config=self.config,
            logctx=logctx,
        )

        env_layout.addWidget(self.environment_table)

        env_buttons = QHBoxLayout()

        self.btn_add_env = QPushButton("Add")
        self.btn_edit_env = QPushButton("Edit")
        self.btn_delete_env = QPushButton("Delete")
        self.btn_toggle_env = QPushButton("Toggle")

        env_buttons.addWidget(self.btn_add_env)
        env_buttons.addWidget(self.btn_edit_env)
        env_buttons.addWidget(self.btn_delete_env)
        env_buttons.addStretch()
        env_buttons.addWidget(self.btn_toggle_env)
        self.btn_add_env.setEnabled(True)
        self.btn_edit_env.setEnabled(False)
        self.btn_delete_env.setEnabled(False)
        self.btn_toggle_env.setEnabled(False)
        self.btn_add_env.setToolTip("Add a new Environment Variable")
        self.btn_edit_env.setToolTip("Edit the Current Environment Variable")
        self.btn_delete_env.setToolTip("Remove the selected Environment Variable")
        self.btn_toggle_env.setToolTip("Toggle the Environment Variable Status (Enable/Disable)")
        env_layout.addLayout(env_buttons)

        main_layout.addWidget(env_group, 0)

        #
        # Scheduled Tasks
        #
        cron_group = QGroupBox("Scheduled Tasks")
        cron_layout = QVBoxLayout(cron_group)

        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=logctx,
        )

        cron_layout.addWidget(self.cron_table)

        cron_buttons = QHBoxLayout()

        self.btn_add_task = QPushButton("Add")
        self.btn_edit_task = QPushButton("Edit")
        self.btn_delete_task = QPushButton("Delete")
        self.btn_toggle_task = QPushButton("Toggle")

        cron_buttons.addWidget(self.btn_add_task)
        cron_buttons.addWidget(self.btn_edit_task)
        cron_buttons.addWidget(self.btn_delete_task)
        cron_buttons.addStretch()
        cron_buttons.addWidget(self.btn_toggle_task)
        self.btn_add_task.setEnabled(True)
        self.btn_edit_task.setEnabled(False)
        self.btn_delete_task.setEnabled(False)
        self.btn_toggle_task.setEnabled(False)
        self.btn_add_task.setToolTip("Add a new Scheduled Task")
        self.btn_edit_task.setToolTip("Edit the Current Scheduled Task")
        self.btn_delete_task.setToolTip("Remove the selected Scheduled Task")
        self.btn_toggle_task.setToolTip("Toggle the Scheduled Task Status (Enable/Disable)")

        cron_layout.addLayout(cron_buttons)

        main_layout.addWidget(cron_group, 1)
        
        self.environment_table.itemSelectionChanged.connect(
            self._environment_selected
        )

        self.cron_table.itemSelectionChanged.connect(
            self._task_selected
        )
        self.update_environment_buttons()
        self.update_task_buttons()

    def _environment_selected(self):
        if self.environment_table.selectionModel().hasSelection():
            self.cron_table.blockSignals(True)
            self.cron_table.clearSelection()
            self.cron_table.clearFocus()
            self.cron_table.blockSignals(False)
        self.update_environment_buttons()
        self.update_task_buttons()    
    def _task_selected(self):
        if self.cron_table.selectionModel().hasSelection():
            self.environment_table.blockSignals(True)
            self.environment_table.clearSelection()
            self.environment_table.clearFocus()
            self.environment_table.blockSignals(False)
        self.update_task_buttons()    
        self.update_environment_buttons()
    def _resize_environment_table(self):
        rows = self.environment_table.rowCount()
        visible_rows = min(max(rows, 1), 5)
        header_height = self.environment_table.horizontalHeader().height()
        row_height = self.environment_table.verticalHeader().defaultSectionSize()
        table_height = (
            header_height +
            (visible_rows * row_height) +
            4
        )
        self.environment_table.setMinimumHeight(table_height)
        self.environment_table.setMaximumHeight(table_height)
    def populate(self, tasks, variables):
        """
        Populate both tables.
        """
        self.environment_table.populate(variables)
        self.cron_table.populate(tasks)
        self._resize_environment_table()
    def update_environment_buttons(self):
        selected = (
            self.environment_table.selected_row() >= 0
        )
        self.btn_edit_env.setEnabled(selected)
        self.btn_delete_env.setEnabled(selected)
        self.btn_toggle_env.setEnabled(selected)
    def update_task_buttons(self):
        selected = (
            self.cron_table.selected_row() >= 0
        )

        self.btn_edit_task.setEnabled(selected)
        self.btn_delete_task.setEnabled(selected)
        self.btn_toggle_task.setEnabled(selected)
    