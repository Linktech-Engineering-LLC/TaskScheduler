# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-31
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""


from uuid import uuid4

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..cron import CronEntry, CronJobEditor, CronTableWidget
from ..environment import EnvironmentTableWidget, EnvironmentVariable, EnvironmentVariableEditor
from ..logic import SystemdManager
from ..models import (
    LoadedCollection,
    StagedSchedule,
    StageFlags,
    Staging,
)
from ..systemd import (
    SystemdJobEditor,
    SystemdTableWidget,
    SystemdTask,
    check_cron_compatibility,
)
from ..ui.widgets import ActionPanel, SchedulerPanel


class SystemdView(QWidget):

    dirtyChanged = Signal(bool)
    conversionAvailable = Signal(bool)
    validationRequested = Signal(list)

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
        staging: Staging | None = None,
        parent=None,
    ):
        self.config = config or {}
        self.logctx = logctx
        self.active_selected: str | None = None
        self.cron_dirty = False
        self.scheduler_dirty = False
        self.cron_rows: list[CronEntry] = []
        self.environment_rows: list[EnvironmentVariable] = []
        self.systemd_rows: list[SystemdTask] = [] 
        self.systemd_mgr = SystemdManager(
            config=self.config,
            logctx=self.logctx
        )

        super().__init__(parent)
        self.timespan_validator = None
        self.staging = staging if staging is not None else Staging()
        self.loaded_cron: LoadedCollection[CronEntry] = LoadedCollection()
        self.build_ui()
        self._wire_signals()
        self.populate(
            environment_variables=self.environment_rows,
            cron_tasks=self.cron_rows,
            systemd_timers=self.systemd_rows
        )
        for mode in ["cron", "systemd"]:
            self.set_dirty(False, mode)

    def build_ui(self) -> None:
        self.main_layout = QVBoxLayout(self)

        self.panel_splitter = QSplitter(
            Qt.Orientation.Vertical
        )
        con_group = QGroupBox("Cron Schedule")
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.environment_table = EnvironmentTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.environment_panel = self.create_scheduler_panel(
            title="Environment",
            widget=self.environment_table,
            show_run=False,
        )
        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.cron_panel = self.create_scheduler_panel(
            title="Tasks",
            widget=self.cron_table,
        )
        self.cron_actions = ActionPanel()
        splitter.addWidget(self.environment_panel)
        splitter.addWidget(self.cron_panel)
        splitter.addWidget(self.cron_actions)
        con_layout = QVBoxLayout(con_group)
        con_layout.addWidget(splitter)
        self.systemd_table = SystemdTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.panel_splitter.addWidget(con_group)
        self.systemd_panel = self.create_scheduler_panel(
            title="Systemd Timers",
            widget=self.systemd_table,
        )
        self.panel_splitter.addWidget(self.systemd_panel)
        self.main_layout.addWidget(
            self.panel_splitter,
            1
        )
        self.systemd_actions = ActionPanel()
        self.main_layout.addWidget(self.systemd_actions)
    def _clear_other_selections(
        self,
        active_table,
    ) -> None:
        for table in (
            self.environment_table,
            self.cron_table,
            self.systemd_table,
        ):
            if table is active_table:
                continue
            previous = table.blockSignals(True)

            try:
                table.clearSelection()
                table.clearFocus()
            finally:
                table.blockSignals(previous)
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

    def _update_panel_selection(
        self,
        panel: SchedulerPanel,
        table,
    ) -> None:
        panel.set_buttons_enabled(
            table.selected_row() >= 0
        )
    def _environment_selected(self) -> None:
        self._selection_changed(self.environment_table)


    def _cron_selected(self) -> None:
        self._selection_changed(self.cron_table)


    def _systemd_selected(self) -> None:
        self._selection_changed(self.systemd_table)
        
    def _delete_entry(
        self,
        table,
        rows,
        title: str,
        message: str,
    ) -> None:
        row = table.selected_row()
        if row < 0 or row >= len(rows):
            return

        reply = QMessageBox.question(
            self,
            title,
            message,
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        del rows[row]
        table.populate(rows)

        if table is self.environment_table:
            self._resize_environment_table()
        self.set_dirty(True, "systemd" if table is self.systemd_table else "cron")
        self.clear_selections()
    def _selection_changed(self, active_table=None) -> None:
        """
        Synchronize table selections, action buttons,
        and conversion availability.
        """

        if active_table is not None and active_table.selected_row() >= 0:
            self._clear_other_selections(active_table)

        env_row = self.environment_table.selected_row()
        cron_row = self.cron_table.selected_row()
        systemd_row = self.systemd_table.selected_row()

        self.active_selected = None
        compatible = False

        if cron_row >= 0:
            self.active_selected = "cron"
            compatible = True

        elif env_row >= 0:
            self.active_selected = "cron"

        elif 0 <= systemd_row < len(self.systemd_rows):
            self.active_selected = "systemd"

            task = self.systemd_rows[systemd_row]
            result = check_cron_compatibility(task)
            compatible = result.compatible

        self.conversionAvailable.emit(compatible)

        self._update_panel_selection(
            self.environment_panel,
            self.environment_table,
        )

        self._update_panel_selection(
            self.cron_panel,
            self.cron_table,
        )

        self._update_panel_selection(
            self.systemd_panel,
            self.systemd_table,
        )

    def _wire_signals(self) -> None:
        self.environment_table.itemSelectionChanged.connect(
            self._environment_selected
        )
        self.cron_table.itemSelectionChanged.connect(
            self._cron_selected
        )
        self.systemd_table.itemSelectionChanged.connect(
            self._systemd_selected
        )
        self.cron_table.itemDoubleClicked.connect(self.on_cron_row_double_clicked)
        self.cron_panel.btn_add.clicked.connect(self.new_cron_job)
        self.cron_panel.btn_edit.clicked.connect(self.edit_cron_job)
        self.cron_panel.btn_delete.clicked.connect(self.delete_cron_job)
        self.cron_panel.toggleRequested.connect(self.toggle_cron_job)

        self.environment_table.itemDoubleClicked.connect(self.on_env_row_double_clicked)
        self.environment_panel.btn_add.clicked.connect(self.new_env_job)
        self.environment_panel.btn_edit.clicked.connect(self.edit_env_job)
        self.environment_panel.btn_delete.clicked.connect(self.delete_env_job)
        self.environment_panel.toggleRequested.connect(self.toggle_env_job)
        
        self.systemd_panel.btn_add.clicked.connect(self.new_systemd_task)

    def clear_selections(self) -> None:

        for table in (
            self.environment_table,
            self.cron_table,
            self.systemd_table,
        ):
            previous = table.blockSignals(True)

            try:
                table.clearSelection()
                table.clearFocus()
            finally:
                table.blockSignals(previous)

        self._selection_changed()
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
    def cron_view_selection(self) -> None:
        self.clear_selections()
        self._resize_environment_table()


    def systemd_view_selection(self) -> None:
        self.clear_selections()
    def on_cron_row_double_clicked(self, item):
        row = item.row()
        self.cron_table.selectRow(row)
        self.edit_cron_job()
    def on_env_row_double_clicked(self, item):
        row = item.row()
        self.environment_table.selectRow(row)
        self.edit_env_job()


    def populate(
        self,
        cron_tasks,
        environment_variables,
        systemd_timers,
    ) -> None:

        self.cron_rows = list(cron_tasks)
        self.environment_rows = list(environment_variables)
        self.systemd_rows = list(systemd_timers)

        self.environment_table.populate(
            self.environment_rows
        )

        self.cron_table.populate(
            self.cron_rows
        )

        self.systemd_table.populate(
            self.systemd_rows
        )

        self._resize_environment_table()
        self.clear_selections()
    def set_dirty(
        self,
        dirty: bool,
        domain: str,
    ) -> None:

        match domain:
            case "cron":
                self.cron_dirty = dirty

            case "systemd":
                self.scheduler_dirty = dirty

            case _:
                raise ValueError(
                    f"Unknown dirty-state domain: {domain}"
                )

        self.cron_actions.btn_save.setEnabled(
            self.cron_dirty
        )

        self.systemd_actions.btn_save.setEnabled(
            self.scheduler_dirty
        )

        self.dirtyChanged.emit(
            self.cron_dirty or self.scheduler_dirty
        )
    def clear_cron_dirty(self) -> None:
        self.set_dirty(False, "cron")
    def clear_systemd_dirty(self) -> None:
        self.set_dirty(False, "systemd")
    def show_history(self, user: str):
        cron_history = self.systemd_mgr.get_cron_archives(user)
        systemd_history = self.systemd_mgr.get_systemd_archives(user)
        self.cron_actions.btn_history.setEnabled(cron_history)
        self.systemd_actions.btn_history.setEnabled(systemd_history)
    def new_cron_job(self) -> None:
        """
        Create and stage a new cron schedule.

        No installed crontab is modified.
        """

        dlg = CronJobEditor(self)

        if not dlg.exec():
            return

        entry = dlg.get_cron_entry()

        valid, message = entry.validate()

        if not valid:
            QMessageBox.warning(
                self,
                "Invalid Cron Schedule",
                message,
            )
            return

        # Stage the proposed creation.
        staged = StagedSchedule(
            session_id=uuid4().hex,
            original=None,
            proposed=entry,
            flags=StageFlags.CREATED | StageFlags.VALID,
        )

        self.staging.cron.tasks.append(staged)

        # Update the displayed working collection.
        self.cron_rows.append(entry)
        self.cron_table.populate(self.cron_rows)

        # Existing dirty-state UI until unified Actions arrives.
        self.set_dirty(True, "cron")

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
            self.set_dirty(True, "cron")
            self.cron_table.populate(self.cron_rows)
        self.cron_view_selection()
    def delete_cron_job(self):
        row = self.cron_table.selected_row()
        if row < 0:
            return

        entry = self.cron_rows[row]

        self._delete_entry(
            table=self.cron_table,
            rows=self.cron_rows,
            title="Delete Scheduled Task",
            message=(
                "Delete the selected scheduled task?\n\n"
                f"Command: {entry.command}\n"
                f"Comment: {entry.comment}"
            ),
        )
    
    def toggle_cron_job(self):
        row = self.cron_table.selected_row()
        if row < 0:
            return
        entry = self.cron_rows[row]
        entry.enabled = not entry.enabled
        self.cron_table.populate(self.cron_rows)
        self.set_dirty(True, "cron")
        self.cron_view_selection()
    def new_env_job(self):
        dlg = EnvironmentVariableEditor(
            existing_variables=self.environment_rows,
            parent=self,
        )
        if dlg.exec():
            self.environment_rows.append(
                dlg.get_variable()
            )
            self.environment_table.populate(self.environment_rows)
            self._resize_environment_table()
            self.set_dirty(True, "cron")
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
            self.environment_table.populate(self.environment_rows)
            self._resize_environment_table()
            self.set_dirty(True, "cron")
        self.cron_view_selection()
    def delete_env_job(self):
        row = self.environment_table.selected_row()
        if row < 0:
            return

        entry = self.environment_rows[row]

        self._delete_entry(
            table=self.environment_table,
            rows=self.environment_rows,
            title="Delete Environment Variable",
            message=(
                "Delete the selected environment variable?\n\n"
                f"Name: {entry.name}\n"
                f"Value: {entry.value}"
            ),
        )
    def toggle_env_job(self):
        variable = self.environment_table.selected_variable(
            self.environment_rows
        )
        if variable is None:
            return
        variable.enabled = not variable.enabled
        self.environment_table.populate(self.environment_rows)
        self.set_dirty(True, "cron")
        self.cron_view_selection()
    def delete_systemd_job(self):
        row = self.systemd_table.selected_row()
        if row < 0:
            return

        entry = self.systemd_rows[row]

        self._delete_entry(
            table=self.systemd_table,
            rows=self.systemd_rows,
            title="Delete Systemd Timer",
            message=(
                "Delete the selected systemd timer?\n\n"
                f"Timer: {entry.name}"
            ),
        )
        
    def new_systemd_task(self):
        sender = self.sender()

        # Existing code follows
        dlg = SystemdJobEditor(self)
        dlg.timer_panel.set_edit_mode(False)
        dlg.validationRequested.connect(
            self.validationRequested.emit
        )
        
        dlg.timer_panel.timespan_validator = (
            self.timespan_validator
        )
        
        self._systemd_editor = dlg

        if dlg.exec():
            task = dlg.get_systemd_task()

            self.systemd_rows.append(task)

            self.set_dirty(True, "systemd")

            self.systemd_table.populate(self.systemd_rows)

        self.systemd_view_selection()
    def show_validation_result(
        self,
        success: bool,
        message: str,
    ) -> None:

        if self._systemd_editor:
            self._systemd_editor.show_validation_result(
                success,
                message,
            )
                    