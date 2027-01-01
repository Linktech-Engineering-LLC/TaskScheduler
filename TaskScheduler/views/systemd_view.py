# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2027-01-01
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from dataclasses import replace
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
    def find_duplicate_cron_entry(
        self,
        candidate: CronEntry,
    ) -> CronEntry | None:
        """
        Return the conflicting Cron entry, if one exists.
        """
        for existing in self.cron_rows:
            if candidate.is_duplicate(existing):
                return existing

        return None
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

        # Check for duplicate schedules.
        duplicate = self.find_duplicate_cron_entry(entry)

        if duplicate is not None:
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
            return

        # Stage the proposed creation.
        session_id = uuid4().hex

        staged = StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=replace(entry),
            flags=StageFlags.CREATED | StageFlags.VALID,
        )

        self.staging.cron.tasks.append(staged)

        self.cron_rows.append(replace(entry))
        self.cron_session_ids.append(session_id)
        self.cron_table.populate(self.cron_rows)
        # Existing dirty-state UI until unified Actions arrives.
        self.set_dirty(True, "cron")

        self.cron_view_selection()
    def edit_cron_job(self) -> None:
        """Edit a Cron schedule and stage the resulting change."""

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

        # Preserve the schedule's installation source.
        proposed.source = current.source

        valid, message = proposed.validate()

        if not valid:
            QMessageBox.warning(
                self,
                "Invalid Cron Schedule",
                message,
            )
            return

        # Exclude the selected entry from duplicate detection.
        duplicate = next(
            (
                existing
                for index, existing in enumerate(self.cron_rows)
                if index != row
                and proposed.is_duplicate(existing)
            ),
            None,
        )

        if duplicate is not None:
            QMessageBox.warning(
                self,
                "Duplicate Cron Schedule",
                (
                    "This schedule already exists:\n\n"
                    f"Schedule: {duplicate.schedule_string()}\n"
                    f"Command: {duplicate.command}"
                ),
            )
            return

        staged_entries = self.staging.cron.tasks

        # Find any existing staged change for this schedule.
        staged_index = next(
            (
                index
                for index, staged in enumerate(staged_entries)
                if staged.session_id == session_id
            ),
            None,
        )

        if staged_index is not None:
            previous = staged_entries[staged_index]

            if previous.original is None:
                # Editing a newly created schedule.
                staged_entries[staged_index] = StagedSchedule(
                    session_id=session_id,
                    original=None,
                    proposed=replace(proposed),
                    flags=StageFlags.CREATED | StageFlags.VALID,
                )

            elif proposed == previous.original:
                # Modification has been completely undone.
                del staged_entries[staged_index]

            else:
                staged_entries[staged_index] = StagedSchedule(
                    session_id=session_id,
                    original=previous.original,
                    proposed=replace(proposed),
                    flags=StageFlags.MODIFIED | StageFlags.VALID,
                )

        else:
            # First modification of an existing loaded schedule.
            loaded = self.loaded_cron.get(session_id)

            if loaded is None:
                raise RuntimeError(
                    f"Cron schedule identity not found: {session_id}"
                )

            if proposed != loaded.schedule:
                staged_entries.append(
                    StagedSchedule(
                        session_id=session_id,
                        original=replace(loaded.schedule),
                        proposed=replace(proposed),
                        flags=StageFlags.MODIFIED | StageFlags.VALID,
                    )
                )

        # Update the working collection.
        self.cron_rows[row] = replace(proposed)

        self.cron_table.populate(self.cron_rows)

        # Dirty state reflects actual pending Cron changes.
        self.set_dirty(self.staging.cron.dirty, "cron")

        self.cron_view_selection()
    def delete_cron_job(self) -> None:
        """
        Delete a Cron entry from the working collection.

        Existing schedules are staged for deletion.
        Newly created schedules are removed from staging.

        No installed crontab is modified.
        """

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

        staged_entries = self.staging.cron.tasks

        # Find an existing staged change.
        staged_index = next(
            (
                index
                for index, staged in enumerate(staged_entries)
                if staged.session_id == session_id
            ),
            None,
        )

        if staged_index is not None:
            previous = staged_entries[staged_index]

            if previous.original is None:
                # Created, then deleted before installation.
                # Cancel the creation entirely.
                del staged_entries[staged_index]

            else:
                # Previously modified existing schedule.
                # Preserve the original installed state.
                staged_entries[staged_index] = StagedSchedule(
                    session_id=session_id,
                    original=replace(previous.original),
                    proposed=None,
                    flags=StageFlags.DELETED | StageFlags.VALID,
                )

        else:
            # First change to an existing loaded schedule.
            loaded = self.loaded_cron.get(session_id)

            if loaded is None:
                raise RuntimeError(
                    f"Cron schedule identity not found: {session_id}"
                )

            staged_entries.append(
                StagedSchedule(
                    session_id=session_id,
                    original=replace(loaded.schedule),
                    proposed=None,
                    flags=StageFlags.DELETED | StageFlags.VALID,
                )
            )

        # Remove the entry and its identity together.
        del self.cron_rows[row]
        del self.cron_session_ids[row]

        # Refresh the displayed working collection.
        self.cron_table.populate(self.cron_rows)

        # Reflect actual pending changes.
        self.set_dirty(self.staging.cron.dirty, "cron")

        self.cron_view_selection()
    def toggle_cron_job(self) -> None:
        """
        Toggle a Cron entry's enabled state.

        Changes are staged without modifying the
        installed crontab.
        """

        row = self.cron_table.selected_row()

        if row < 0 or row >= len(self.cron_rows):
            return

        current = self.cron_rows[row]
        session_id = self.cron_session_ids[row]

        # Never mutate the working or original entry directly.
        proposed = replace(
            current,
            enabled=not current.enabled,
        )

        staged_entries = self.staging.cron.tasks

        # Find any existing staged change.
        staged_index = next(
            (
                index
                for index, staged in enumerate(staged_entries)
                if staged.session_id == session_id
            ),
            None,
        )

        if staged_index is not None:
            previous = staged_entries[staged_index]

            if previous.original is None:
                # Toggle a newly created schedule.
                staged_entries[staged_index] = StagedSchedule(
                    session_id=session_id,
                    original=None,
                    proposed=replace(proposed),
                    flags=StageFlags.CREATED | StageFlags.VALID,
                )

            elif proposed == previous.original:
                # Returned completely to the original state.
                del staged_entries[staged_index]

            else:
                # Update an existing modification.
                staged_entries[staged_index] = StagedSchedule(
                    session_id=session_id,
                    original=replace(previous.original),
                    proposed=replace(proposed),
                    flags=StageFlags.MODIFIED | StageFlags.VALID,
                )

        else:
            # First modification of an existing schedule.
            loaded = self.loaded_cron.get(session_id)

            if loaded is None:
                raise RuntimeError(
                    f"Cron schedule identity not found: {session_id}"
                )

            staged_entries.append(
                StagedSchedule(
                    session_id=session_id,
                    original=replace(loaded.schedule),
                    proposed=replace(proposed),
                    flags=StageFlags.MODIFIED | StageFlags.VALID,
                )
            )

        # Update the working collection.
        self.cron_rows[row] = replace(proposed)

        # Refresh the table.
        self.cron_table.populate(self.cron_rows)

        # Dirty state reflects pending changes.
        self.set_dirty(self.staging.cron.dirty, "cron")

        self.cron_view_selection()

    def new_env_job(self) -> None:
        """
        Create and stage a new Cron environment variable.

        No installed crontab is modified.
        """

        dlg = EnvironmentVariableEditor(
            existing_variables=self.environment_rows,
            parent=self,
        )

        if not dlg.exec():
            return

        variable = dlg.get_variable()
        session_id = uuid4().hex

        # Stage the proposed creation.
        staged = StagedSchedule(
            session_id=session_id,
            original=None,
            proposed=replace(variable),
            flags=StageFlags.CREATED | StageFlags.VALID,
        )

        self.staging.cron.environment.append(staged)

        # Update the working collection and identity mapping.
        self.environment_rows.append(replace(variable))
        self.environment_session_ids.append(session_id)
        # Refresh the environment table.
        self.environment_table.populate(self.environment_rows)
        self._resize_environment_table()

        # Dirty state reflects all pending Cron changes.
        self.set_dirty(self.staging.cron.dirty, "cron")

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
                    