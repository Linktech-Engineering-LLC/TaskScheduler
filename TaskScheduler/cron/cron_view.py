# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-11-22
 Modified: 2026-12-05
 File: TaskScheduler/ui/cron/cron_view.py
 Version: 1.0.0
 Description: Composite Cron View
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..environment import EnvironmentTableWidget, EnvironmentVariable, EnvironmentVariableEditor
from . import CronEntry, CronJobEditor, CronTableWidget


class CronView(QWidget):
    """
    Composite Cron UI consisting of:

        Environment Variables
        Scheduled Tasks

    MainWindow wires all signals and business logic.
    """
    cronChanged = Signal()

    dirtyChanged = Signal(bool)

    saveRequested = Signal()
    reloadRequested = Signal()
    transferRequested = Signal()
    previousRequested = Signal()
    runRequested = Signal()

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
        parent=None,
    ):
        super().__init__(parent)

        self.config = config or {}
        self.cron_rows: list[CronEntry] = []
        self.environment_rows: list[EnvironmentVariable] = []
        self.cron_dirty = False
        self._build_ui(logctx)
        self._wire_signals()
        self.update_environment_buttons()
        self.update_task_buttons()
        self._set_dirty(self.cron_dirty)
    # ============================================================
    # UI Construction
    # ============================================================
    def _build_ui(self, logctx):
        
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
        self.btn_run_task = QPushButton("Run")

        cron_buttons.addWidget(self.btn_add_task)
        cron_buttons.addWidget(self.btn_edit_task)
        cron_buttons.addWidget(self.btn_delete_task)
        cron_buttons.addWidget(self.btn_run_task)
        cron_buttons.addStretch()
        cron_buttons.addWidget(self.btn_toggle_task)
        self.btn_add_task.setEnabled(True)
        self.btn_add_task.setToolTip("Add a new Scheduled Task")
        self.btn_edit_task.setToolTip("Edit the Current Scheduled Task")
        self.btn_delete_task.setToolTip("Remove the selected Scheduled Task")
        self.btn_toggle_task.setToolTip("Toggle the Scheduled Task Status (Enable/Disable)")
        self.btn_run_task.setToolTip("Execute the selected command")

        main_layout.addWidget(cron_group, 1)

        cron_layout.addLayout(cron_buttons)
        
        actions_group = QGroupBox("Actions")
        actions_layout = QHBoxLayout(actions_group)

        self.btn_transfer = QPushButton("Transfer")
        self.btn_save = QPushButton("&Save")
        self.btn_reload = QPushButton("Re&load")
        self.btn_previous = QPushButton("&Previous")
        actions_group = QGroupBox("Actions")
        actions_layout = QHBoxLayout(actions_group)
        actions_layout.addStretch()
        actions_layout.addWidget(self.btn_transfer)
        actions_layout.addWidget(self.btn_save)
        actions_layout.addWidget(self.btn_reload)
        actions_layout.addWidget(self.btn_previous)
        self.btn_reload.setEnabled(True)
        self.btn_transfer.setToolTip("Transfer Task to Systemd")
        self.btn_save.setToolTip("Save and reload crontab")
        self.btn_reload.setToolTip("Cancel all changes and reload crontab")
        self.btn_previous.setToolTip("Browse Previous crontabs")

        actions_layout.addStretch()

        main_layout.addWidget(actions_group)        
    # ============================================================
    # Signals
    # ============================================================
    def _wire_signals(self):
        self.environment_table.itemSelectionChanged.connect(self._environment_selected)
        self.cron_table.itemSelectionChanged.connect(self._task_selected)
        self.cron_table.itemDoubleClicked.connect(self.on_cron_row_double_clicked)
        self.environment_table.itemDoubleClicked.connect(self.on_env_row_double_clicked)
        self.btn_add_task.clicked.connect(self.new_cron_job)
        self.btn_edit_task.clicked.connect(self.edit_cron_job)
        self.btn_delete_task.clicked.connect(self.delete_cron_job)
        self.btn_add_env.clicked.connect(self.new_env_job)
        self.btn_edit_env.clicked.connect(self.edit_env_job)
        self.btn_delete_env.clicked.connect(self.delete_env_job)
        self.btn_toggle_env.clicked.connect(self.toggle_env_job)
        self.btn_toggle_task.clicked.connect(self.toggle_cron_job)
        self.btn_save.clicked.connect(self.saveRequested.emit)
        self.btn_reload.clicked.connect(self.reloadRequested.emit)
        self.btn_previous.clicked.connect(self.previousRequested.emit)
        self.btn_run_task.clicked.connect(self.runRequested.emit)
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
    def _set_dirty(self, dirty: bool):
        self.cron_dirty = dirty
        self.btn_save.setEnabled(dirty)
        self.dirtyChanged.emit(dirty)
    # ============================================================
    # Cron CRUD (stubs)
    # ============================================================
    def new_cron_job(self):
        dlg = CronJobEditor(self)
        if dlg.exec():
            entry = dlg.get_cron_entry()
            self.cron_rows.append(entry)
            self.cron_dirty = True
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
            self.cron_dirty = True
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
        self.cron_dirty = True
        self.populate(self.cron_rows, self.environment_rows)
        self.cron_view_selection()
    def toggle_cron_job(self):
        variable = self.cron_table.selected_variable(
            self.cron_rows
        )
        if variable is None:
            return
        variable.enabled = not variable.enabled
        self.populate(self.cron_rows, self.environment_rows)
        self._set_dirty(True)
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
            self._set_dirty(True)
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
            self._set_dirty(True)
        self.cron_view_selection()
    def delete_env_job(self):
        row = self.environment_table.selected_row()
        if row < 0:
            return
        entry = self.cron_rows[row]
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
        self._set_dirty(True)
        self.cron_view_selection()
    def toggle_env_job(self):
        variable = self.environment_table.selected_variable(
            self.environment_rows
        )
        if variable is None:
            return
        variable.enabled = not variable.enabled
        self.populate(self.cron_rows, self.environment_rows)
        self._set_dirty(True)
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
        self._set_dirty(self.cron_dirty)
    def update_environment_buttons(self):
        selected = (
            self.environment_table.selected_row() >= 0
        )
        self.btn_edit_env.setEnabled(selected)
        self.btn_delete_env.setEnabled(selected)
        self.btn_toggle_env.setEnabled(selected)
        self.btn_save.setEnabled(self.cron_dirty)
    def update_task_buttons(self):
        selected = (
            self.cron_table.selected_row() >= 0
        )
        self.btn_edit_task.setEnabled(selected)
        self.btn_delete_task.setEnabled(selected)
        self.btn_toggle_task.setEnabled(selected)
        self.btn_transfer.setEnabled(selected)
        self.btn_run_task.setEnabled(selected)
    