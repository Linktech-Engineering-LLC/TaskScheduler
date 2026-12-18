# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-11-22
 Modified: 2026-12-18
 File: TaskScheduler/views/cron_view.py
 Version: 1.0.0
 Description: Composite Cron View
"""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QMessageBox,
    QPushButton,
)

from ..cron import CronJobEditor, CronTableWidget
from ..environment import EnvironmentTableWidget, EnvironmentVariableEditor
from . import BaseSchedulerView


class CronView(BaseSchedulerView):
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
        self.config = config or {}
        self.logctx = logctx
        super().__init__(parent)

        self._wire_signals()
        self.update_environment_buttons()
        self.update_task_buttons()
        self.set_dirty(False)
    # ============================================================
    # Signals
    # ============================================================
    def _wire_signals(self):
        self.environment_table.itemSelectionChanged.connect(self._environment_selected)
        self.cron_table.itemSelectionChanged.connect(self._task_selected)
        self.cron_table.itemDoubleClicked.connect(self.on_cron_row_double_clicked)
        self.environment_table.itemDoubleClicked.connect(self.on_env_row_double_clicked)
        self.cron_panel.btn_add.clicked.connect(self.new_cron_job)
        self.cron_panel.btn_edit.clicked.connect(self.edit_cron_job)
        self.cron_panel.btn_delete.clicked.connect(self.delete_cron_job)
        self.environment_panel.btn_add.clicked.connect(self.new_env_job)
        self.environment_panel.btn_edit.clicked.connect(self.edit_env_job)
        self.environment_panel.btn_delete.clicked.connect(self.delete_env_job)
        self.environment_panel.btn_toggle.clicked.connect(self.toggle_env_job)
        self.cron_panel.btn_toggle.clicked.connect(self.toggle_cron_job)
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
    # ============================================================
    # Cron CRUD (stubs)
    # ============================================================
    def create_task_table(self):

        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=self.logctx,
        )

        return self.cron_table
    
    def new_cron_job(self):
        dlg = CronJobEditor(self)
        if dlg.exec():
            entry = dlg.get_cron_entry()
            self.cron_rows.append(entry)
            self.set_dirty(True)
            self.populate(self.cron_rows, self.environment_rows)
        self.cron_view_selection()
    def edit_cron_job(self):
        row = self.cron_table.currentRow()
        if row < 0:
            return
        entry = self.cron_rows[row]
        dlg = CronJobEditor(self)
        dlg.set_cron_entry(entry)
        if dlg.exec():
            self.cron_rows[row] = dlg.get_cron_entry()
            self.set_dirty(True)
            self.populate(self.cron_rows, self.environment_rows)
        self.cron_view_selection()
    def delete_cron_job(self):
        row = self.cron_table.currentRow()
        if row < 0:
            return
        entry = self.cron_rows[row]
        reply = QMessageBox.question(
            self,
            "Delete Scheduled Task",
            (
                "Delete the selected scheduled task?\n\n"
                f"Command: {entry.command}\n"
                f"Comment: {entry.comment}"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        del self.cron_rows[row]
        self.set_dirty(True)
        self.populate(self.cron_rows, self.environment_rows)
        self.cron_view_selection()
    def toggle_cron_job(self):
        row = self.cron_table.selected_row()

        if row < 0:
            return

        entry = self.cron_rows[row]

        entry.enabled = not entry.enabled

        self.populate(
            self.cron_rows,
            self.environment_rows,
        )

        self.set_dirty(True)
        self.cron_view_selection()
    
    def cron_view_selection(self):
        #
        # Task selection
        #
        self.cron_table.clearSelection()
        self.cron_table.clearFocus()
        #
        # Environment selection
        #
        self.environment_table.clearSelection()
        self.environment_table.clearFocus()
        #
        # Button state
        #
        self.update_environment_buttons()
        self.update_task_buttons()
    def new_env_job(self):
        dlg = EnvironmentVariableEditor(
            existing_variables=self.environment_rows,
            parent=self,
        )
        if dlg.exec():
            self.environment_rows.append(
                dlg.get_variable()
            )
            self.populate(self.cron_rows, self.environment_rows)
            self._resize_environment_table()
            self.set_dirty(True)
        self.cron_view_selection()

    def edit_env_job(self):
        variable = self.environment_table.selected_variable(
            self.environment_rows
        )
        if variable is None:
            return
        dlg = EnvironmentVariableEditor(
            existing_variables=self.environment_rows,
            parent=self,
        )
        dlg.set_variable(variable)
        if dlg.exec():
            row = self.environment_table.selected_row()
            self.environment_rows[row] = (
                dlg.get_variable()
            )
            self.populate(self.cron_rows, self.environment_rows)
            self._resize_environment_table()
            self.set_dirty(True)
        self.cron_view_selection()
    def delete_env_job(self):
        row = self.environment_table.selected_row()
        if row < 0:
            return
        entry = self.environment_rows[row]
        reply = QMessageBox.question(
            self,
            "Delete Environment Variable",
            (
                "Delete the selected environment variable?\n\n"
                f"Command: {entry.command}\n"
                f"Comment: {entry.comment}"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        del self.environment_rows[row]
        self.populate(self.cron_rows, self.environment_rows)
        self._resize_environment_table()
        self.set_dirty(True)
        self.cron_view_selection()
    def toggle_env_job(self):
        variable = self.environment_table.selected_variable(
            self.environment_rows
        )
        if variable is None:
            return
        variable.enabled = not variable.enabled
        self.populate(self.cron_rows, self.environment_rows)
        self.set_dirty(True)
        self.cron_view_selection()
    def on_cron_row_double_clicked(self, item):
        row = item.row()
        self.cron_table.selectRow(row)
        self.edit_cron_job()
    def on_env_row_double_clicked(self, item):
        row = item.row()
        self.environment_table.selectRow(row)
        self.edit_env_job()
    def populate(self, tasks, variables):
        self.cron_rows = list(tasks)
        self.environment_rows = list(variables)
        self.environment_table.populate(self.environment_rows)
        self.cron_table.populate(self.cron_rows)
        self._resize_environment_table()
    def update_environment_buttons(self):
        selected = (
            self.environment_table.selected_row() >= 0
        )
        self.environment_panel.btn_edit.setEnabled(selected)
        self.environment_panel.btn_delete.setEnabled(selected)
        self.environment_panel.btn_toggle.setEnabled(selected)
    def update_task_buttons(self):
        selected = (
            self.cron_table.selected_row() >= 0
        )
        self.cron_panel.btn_edit.setEnabled(selected)
        self.cron_panel.btn_delete.setEnabled(selected)
        self.cron_panel.btn_toggle.setEnabled(selected)
        self.cron_panel.btn_run.setEnabled(selected)

    def scheduler_group_title(self) -> str:

        return "Environment Variables"
    def create_scheduler_widget(self):

        self.environment_table = (
            EnvironmentTableWidget(
                config=self.config,
                logctx=self.logctx,
            )
        )

        return self.environment_table
    def create_scheduler_buttons(self):

        layout = QHBoxLayout()

        self.btn_add_env = QPushButton("Add")
        self.btn_edit_env = QPushButton("Edit")
        self.btn_delete_env = QPushButton("Delete")
        self.btn_toggle_env = QPushButton("Toggle")

        layout.addWidget(self.btn_add_env)
        layout.addWidget(self.btn_edit_env)
        layout.addWidget(self.btn_delete_env)

        layout.addStretch()

        layout.addWidget(self.btn_toggle_env)

        self.btn_add_env.setEnabled(True)

        self.btn_add_env.setToolTip(
            "Add a new Environment Variable"
        )

        self.btn_edit_env.setToolTip(
            "Edit the Current Environment Variable"
        )

        self.btn_delete_env.setToolTip(
            "Remove the selected Environment Variable"
        )

        self.btn_toggle_env.setToolTip(
            "Toggle the Environment Variable Status (Enable/Disable)"
        )

        return layout

    def show_transfer_button(self) -> bool:
        return False  

    def create_panels(self):

        self.environment_table = (
            EnvironmentTableWidget(
                config=self.config,
                logctx=self.logctx,
            )
        )

        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=self.logctx,
        )

        self.environment_panel = (
            self.create_scheduler_panel(
                "Environment Variables",
                self.environment_table,
                show_run=False,
            )
        )

        self.cron_panel = (
            self.create_scheduler_panel(
                "Cron Scheduled Tasks",
                self.cron_table,
            )
        )

        return [
            self.environment_panel,
            self.cron_panel,
        ]
        