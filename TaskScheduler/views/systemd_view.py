# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-16
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..cron import CronEntry, CronTableWidget
from ..environment import EnvironmentTableWidget, EnvironmentVariable
from ..logic import SystemdManager
from ..systemd import SystemdTableWidget, SystemdTask
from ..ui.widgets import ActionPanel, SchedulerPanel


class SystemdView(QWidget):

    dirtyChanged = Signal(bool)

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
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
        self.build_ui()
        self._wire_signals()
        self.populate(
            environment_variables=self.environment_rows,
            cron_tasks=self.cron_rows,
            systemd_timers=self.systemd_rows
        )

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

            table.blockSignals(True)
            table.clearSelection()
            table.clearFocus()
            table.blockSignals(False)        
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
    def _environment_selected(self):
        self._clear_other_selections(self.environment_table)

        self._update_panel_selection(
            self.environment_panel,
            self.environment_table,
        )
        self.active_selected = "cron"
    def _cron_selected(self):
        self._clear_other_selections(self.cron_table)

        self._update_panel_selection(
            self.cron_panel,
            self.cron_table,
        )
        self.active_selected = "cron"
    def _systemd_selected(self):
        self._clear_other_selections(self.systemd_table)

        self._update_panel_selection(
            self.systemd_panel,
            self.systemd_table,
        )
        self.active_selected = "systemd"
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
        self.cron_actions.btn_reload.clicked.connect(
            self.clear_selections
        )
        self.systemd_actions.btn_reload.clicked.connect(
            self.clear_selections
        )
        self.environment_panel.toggleRequested.connect(self.toggle_env_job)
        self.cron_panel.toggleRequested.connect(self.toggle_cron_job)

    def clear_selections(self) -> None:
        self.cron_actions.reloadRequested.emit
        self.systemd_actions.reloadRequested.emit
        for table in (
            self.environment_table,
            self.cron_table,
            self.systemd_table,
        ):
            table.clearSelection()
            table.clearFocus()

        self.environment_panel.set_buttons_enabled(False)
        self.cron_panel.set_buttons_enabled(False)
        self.systemd_panel.set_buttons_enabled(False)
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
    def cron_view_selection(self):
        #
        # Task selection
        #
        self.cron_table.clearSelection()
        self.cron_table.clearFocus()
        #
        # Environment selection
        #
        self._resize_environment_table()
        self.environment_table.clearSelection()
        self.environment_table.clearFocus()
        #
        # Button state
        #
        self.update_environment_buttons()
        self.update_task_buttons()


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
    def set_dirty(
        self,
        dirty: bool,
    ) -> None:

        match self.active_selected:
            case "cron":
                self.cron_actions.btn_save.setEnabled(dirty)
                self.cron_dirty = dirty
            case "systemd":
                self.systemd_actions.btn_save.setEnabled(dirty)
                self.scheduler_dirty = dirty
            case _:
                self.cron_actions.btn_save.setEnabled(dirty)
                self.systemd_actions.btn_save.setEnabled(dirty)
                self.cron_dirty = dirty
                self.scheduler_dirty = dirty
        self.dirtyChanged.emit(
            dirty
        )
    def show_history(self, user: str):
        cron_history = self.systemd_mgr.get_cron_archives(user)
        systemd_history = self.systemd_mgr.get_systemd_archives(user)
        self.cron_actions.btn_history.setEnabled(cron_history)
        self.systemd_actions.btn_history.setEnabled(systemd_history)
    def toggle_cron_job(self):
        row = self.cron_table.selected_row()
        if row < 0:
            return
        entry = self.cron_rows[row]
        entry.enabled = not entry.enabled
        self.cron_table.populate(self.cron_rows)
        self.set_dirty(True)
        self.cron_view_selection()
    def toggle_env_job(self):
        variable = self.environment_table.selected_variable(
            self.environment_rows
        )
        if variable is None:
            return
        variable.enabled = not variable.enabled
        self.environment_table.populate(self.environment_rows)
        self.set_dirty(True)
        self.cron_view_selection()
