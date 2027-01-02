# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2027-01-02
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from dataclasses import replace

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
        self.cron_session_ids: list[str] = []
        self.environment_session_ids: list[str] = []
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
        self.loaded_environment: LoadedCollection[EnvironmentVariable] = LoadedCollection()
        self.build_ui()
        self._wire_signals()
        self.refresh_tables()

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
        splitter.addWidget(self.environment_panel)
        splitter.addWidget(self.cron_panel)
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
        self.action_panel = ActionPanel()
        self.main_layout.addWidget(self.action_panel)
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
    def _resize_table(
        self,
        table,
        max_rows: int = 5,
    ) -> None:
        """
        Size a table to its contents, up to max_rows.

        Additional rows remain accessible through scrolling.
        """

        rows = table.rowCount()
        visible_rows = min(max(rows, 1), max_rows)

        header_height = table.horizontalHeader().height()
        row_height = (
            table.verticalHeader().defaultSectionSize()
        )

        table_height = (
            header_height
            + visible_rows * row_height
            + 4
        )

        table.setMinimumHeight(table_height)
        table.setMaximumHeight(table_height)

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
            self._resize_table(self.environment_table)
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

        self._resize_table(self.environment_table)
        self._resize_table(self.cron_table)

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
        cron_tasks: list[CronEntry],
        environment_variables: list[EnvironmentVariable],
        systemd_timers: list[SystemdTask],
    ) -> None:
        """
        Load schedules and populate the GUI.

        Establish session identities for loaded Cron entries.
        Do not use this method for ordinary table refreshes.

        Pending changes must be resolved before reloading.
        """

        if self.staging.dirty:
            raise RuntimeError(
                "Cannot reload schedules while staged changes exist."
            )

        # Establish the original Cron collection.
        self.loaded_cron.load(
            list(cron_tasks)
        )
        self.cron_session_ids = [
            item.session_id
            for item in self.loaded_cron.entries
        ]
        # Working copies must not share mutable objects
        # with the original loaded collection.
        self.cron_rows = [
            replace(item.schedule)
            for item in self.loaded_cron.entries
        ]

        self.loaded_environment.load(
            list(environment_variables)
        )

        self.environment_session_ids = [
            item.session_id
            for item in self.loaded_environment.entries
        ]

        self.environment_rows = [
            replace(item.schedule)
            for item in self.loaded_environment.entries
        ]
        self.systemd_rows = list(systemd_timers)

        self.refresh_tables()
    def refresh_tables(self) -> None:
        """
        Refresh displayed tables without changing
        loaded identities or staging state.
        """

        self.environment_table.populate(
            self.environment_rows
        )

        self.cron_table.populate(
            self.cron_rows
        )

        self.systemd_table.populate(
            self.systemd_rows
        )

        self._resize_table(self.environment_table)
        self._resize_table(self.cron_table)
        self.clear_selections()

    def set_dirty(
        self,
        dirty: bool,
        domain: str,
    ) -> None:
        """
        Refresh GUI dirty-state indicators.

        Staging is the authoritative source of pending changes.
        """

        if domain not in ("cron", "systemd"):
            raise ValueError(
                f"Unknown dirty-state domain: {domain}"
            )

        # Compatibility while older callers still pass dirty.
        self.cron_dirty = self.staging.cron.dirty
        self.scheduler_dirty = self.staging.systemd.dirty

        # Installation remains disabled until the
        # reviewed installation workflow is implemented.
        self.action_panel.btn_save.setEnabled(False)

        self.dirtyChanged.emit(
            self.staging.dirty
        )
    def clear_cron_dirty(self) -> None:
        self.set_dirty(False, "cron")
    def clear_systemd_dirty(self) -> None:
        self.set_dirty(False, "systemd")
    def show_history(self, user: str) -> None:
        cron_history = self.systemd_mgr.get_cron_archives(user)
        #systemd_history = self.systemd_mgr.get_systemd_archives(user)

        self.action_panel.btn_history.setEnabled(
            bool(cron_history)
        )
    def find_duplicate_cron_entry(
        self,
        candidate: CronEntry,
        exclude_row: int | None = None,
    ) -> CronEntry | None:
        """Find a duplicate Cron entry, optionally excluding one row."""

        for index, existing in enumerate(self.cron_rows):
            if index == exclude_row:
                continue

            if candidate.is_duplicate(existing):
                return existing

        return None
    def refresh_cron_working_view(self) -> None:
        """Refresh the Cron table and pending-change state."""

        self.cron_table.populate(self.cron_rows)

        self.set_dirty(
            self.staging.cron.dirty,
            "cron",
        )

        self.cron_view_selection()
    def show_duplicate_cron_warning(
        self,
        duplicate: CronEntry,
    ) -> None:
        """Display information about a conflicting Cron schedule."""

        QMessageBox.warning(
            self,
            "Duplicate Cron Schedule",
            (
                "This schedule already exists:\n\n"
                f"Schedule: {duplicate.schedule_string()}\n"
                f"Command: {duplicate.command}\n"
                f"Status: {'Enabled' if duplicate.enabled else 'Disabled'}"
            ),
        )
    def new_cron_job(self) -> None:
        """Create and stage a new Cron schedule."""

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

        duplicate = self.find_duplicate_cron_entry(entry)

        if duplicate is not None:
            self.show_duplicate_cron_warning(duplicate)
            return

        session_id = self.staging.cron.stage_task_change(
            original=None,
            proposed=entry,
        )

        self.cron_rows.append(replace(entry))
        self.cron_session_ids.append(session_id)

        self.refresh_cron_working_view()
    def edit_cron_job(self) -> None:
        """Edit and stage an existing Cron schedule."""

        row = self.cron_table.selected_row()

        if row < 0 or row >= len(self.cron_rows):
            return

        current = self.cron_rows[row]
        session_id = self.cron_session_ids[row]

        dlg = CronJobEditor(self)
        dlg.set_cron_entry(replace(current))

        if not dlg.exec():
            return

        proposed = dlg.get_cron_entry()

        # Preserve the installation source.
        proposed.source = current.source

        valid, message = proposed.validate()

        if not valid:
            QMessageBox.warning(
                self,
                "Invalid Cron Schedule",
                message,
            )
            return

        duplicate = self.find_duplicate_cron_entry(
            proposed,
            exclude_row=row,
        )

        if duplicate is not None:
            self.show_duplicate_cron_warning(duplicate)
            return

        loaded = self.loaded_cron.get(session_id)

        original = (
            loaded.schedule
            if loaded is not None
            else None
        )

        self.staging.cron.stage_task_change(
            session_id=session_id,
            original=original,
            proposed=proposed,
        )

        self.cron_rows[row] = replace(proposed)

        self.refresh_cron_working_view()
    def delete_cron_job(self) -> None:
        """Stage deletion of a Cron schedule."""

        row = self.cron_table.selected_row()

        if row < 0 or row >= len(self.cron_rows):
            return

        entry = self.cron_rows[row]
        session_id = self.cron_session_ids[row]

        reply = QMessageBox.question(
            self,
            "Delete Scheduled Task",
            (
                "Delete the selected scheduled task?\n\n"
                f"Schedule: {entry.schedule_string()}\n"
                f"Command: {entry.command}\n"
                f"Comment: {entry.comment}"
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        loaded = self.loaded_cron.get(session_id)

        original = (
            loaded.schedule
            if loaded is not None
            else None
        )

        self.staging.cron.stage_task_change(
            session_id=session_id,
            original=original,
            proposed=None,
        )

        del self.cron_rows[row]
        del self.cron_session_ids[row]

        self.refresh_cron_working_view()
    def toggle_cron_job(self) -> None:
        """Toggle and stage a Cron schedule's enabled state."""

        row = self.cron_table.selected_row()

        if row < 0 or row >= len(self.cron_rows):
            return

        current = self.cron_rows[row]
        session_id = self.cron_session_ids[row]

        proposed = replace(
            current,
            enabled=not current.enabled,
        )

        loaded = self.loaded_cron.get(session_id)

        original = (
            loaded.schedule
            if loaded is not None
            else None
        )

        self.staging.cron.stage_task_change(
            session_id=session_id,
            original=original,
            proposed=proposed,
        )

        self.cron_rows[row] = replace(proposed)

        self.refresh_cron_working_view()
    def get_original_environment(
        self,
        session_id: str,
    ) -> EnvironmentVariable | None:
        """
        Return the original loaded environment variable.

        Newly created variables have no original state.
        """

        loaded = self.loaded_environment.get(session_id)

        return (
            loaded.schedule
            if loaded is not None
            else None
        )
    def refresh_environment_working_view(self) -> None:
        """Refresh environment display and Cron dirty state."""

        self.environment_table.populate(
            self.environment_rows
        )

        self.set_dirty(
            self.staging.cron.dirty,
            "cron",
        )

        self.cron_view_selection()
    def new_env_job(self) -> None:
        """Create and stage a new Cron environment variable."""

        dlg = EnvironmentVariableEditor(
            existing_variables=self.environment_rows,
            parent=self,
        )

        if not dlg.exec():
            return

        variable = dlg.get_variable()

        session_id = self.staging.cron.stage_environment_change(
            original=None,
            proposed=variable,
        )

        self.environment_rows.append(replace(variable))
        self.environment_session_ids.append(session_id)

        self.refresh_environment_working_view()
    def edit_env_job(self) -> None:
        """Edit and stage an environment variable."""

        row = self.environment_table.selected_row()

        if row < 0 or row >= len(self.environment_rows):
            return

        current = self.environment_rows[row]
        session_id = self.environment_session_ids[row]

        dlg = EnvironmentVariableEditor(
            existing_variables=[
                variable
                for index, variable in enumerate(self.environment_rows)
                if index != row
            ],
            parent=self,
        )
        dlg.set_variable(replace(current))

        if not dlg.exec():
            return

        proposed = dlg.get_variable()

        original = self.get_original_environment(
            session_id
        )

        self.staging.cron.stage_environment_change(
            session_id=session_id,
            original=original,
            proposed=proposed,
        )

        self.environment_rows[row] = replace(proposed)

        self.refresh_environment_working_view()
    def delete_env_job(self) -> None:
        """Delete an environment variable through staging."""

        row = self.environment_table.selected_row()

        if row < 0 or row >= len(self.environment_rows):
            return

        entry = self.environment_rows[row]
        session_id = self.environment_session_ids[row]

        reply = QMessageBox.question(
            self,
            "Delete Environment Variable",
            (
                "Delete the selected environment variable?\n\n"
                f"Name: {entry.name}\n"
                f"Value: {entry.value}"
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        original = self.get_original_environment(
            session_id
        )

        self.staging.cron.stage_environment_change(
            session_id=session_id,
            original=original,
            proposed=None,
        )

        # Remove the working entry and its identity together.
        del self.environment_rows[row]
        del self.environment_session_ids[row]

        self.refresh_environment_working_view()
    def toggle_env_job(self) -> None:
        """Toggle and stage an environment variable."""

        row = self.environment_table.selected_row()

        if row < 0 or row >= len(self.environment_rows):
            return

        current = self.environment_rows[row]
        session_id = self.environment_session_ids[row]

        proposed = replace(
            current,
            enabled=not current.enabled,
        )

        original = self.get_original_environment(
            session_id
        )

        self.staging.cron.stage_environment_change(
            session_id=session_id,
            original=original,
            proposed=proposed,
        )

        self.environment_rows[row] = replace(proposed)

        self.refresh_environment_working_view()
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
                    