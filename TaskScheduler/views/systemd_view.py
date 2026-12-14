# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-14
 File: TaskScheduler/views/systemd_view.py
 Version: 1.0.0
 Description: Description of this module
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

from ..cron import CronEntry, CronTableWidget
from ..environment import EnvironmentTableWidget, EnvironmentVariable
from ..systemd import SystemdTableWidget, SystemdTask
from ..ui.widgets import SchedulerPanel


class SystemdView(QWidget):

    dirtyChanged = Signal(bool)
    saveRequested = Signal()
    reloadRequested = Signal()
    transferRequested = Signal()
    historyRequested = Signal()
    runRequested = Signal()

    def __init__(
        self,
        config: dict | None = None,
        logctx: dict | None = None,
        parent=None,
    ):
        self.config = config or {}
        self.logctx = logctx
        self.scheduler_dirty = False
        self.cron_rows: list[CronEntry] = []
        self.environment_rows: list[EnvironmentVariable] = []
        self.systemd_rows: list[SystemdTask] = [] 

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
        self.environment_table = EnvironmentTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.environment_panel = self.create_scheduler_panel(
            title="Environment Variables",
            widget=self.environment_table,
            show_run=False,
        )
        self.panel_splitter.addWidget(self.environment_panel)
        self.cron_table = CronTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.cron_panel = self.create_scheduler_panel(
            title="Cron Scheduled Tasks",
            widget=self.cron_table,
        )
        self.panel_splitter.addWidget(self.cron_panel)
        self.systemd_table = SystemdTableWidget(
            config=self.config,
            logctx=self.logctx
        )
        self.systemd_panel = self.create_scheduler_panel(
            title="Systemd Timers",
            widget=self.systemd_table,
        )
        self.panel_splitter.addWidget(self.systemd_panel)
        self.main_layout.addWidget(
            self.panel_splitter,
            1
        )
        self.main_layout.addWidget(
            self.create_actions_group()
        )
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
    def _cron_selected(self):
        self._clear_other_selections(self.cron_table)

        self._update_panel_selection(
            self.cron_panel,
            self.cron_table,
        )
    def _systemd_selected(self):
        self._clear_other_selections(self.systemd_table)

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
        self.btn_save.clicked.connect(
            self.saveRequested.emit
        )
        self.btn_history.clicked.connect(
            self.historyRequested.emit
        )
        self.btn_reload.clicked.connect(
            self.clear_selections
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

        self.btn_convert = QPushButton(
            "&Convert"
        )

        self.btn_save = QPushButton(
            "&Save"
        )

        self.btn_reload = QPushButton(
            "Re&load"
        )

        self.btn_history = QPushButton(
            "&History"
        )

        layout.addStretch()

        layout.addWidget(
            self.btn_convert
        )
    
        layout.addWidget(
            self.btn_save
        )

        layout.addWidget(
            self.btn_reload
        )

        layout.addWidget(
            self.btn_history
        )

        layout.addStretch()
        self.btn_convert.setToolTip("Convert Compatible Scheduled Task")
        self.btn_save.setToolTip("Save the current scheduler configuration")
        self.btn_reload.setToolTip("Reload the current Schedule")
        self.btn_history.setToolTip("View Schedules in History")
        self.btn_convert.setEnabled(False)
        self.btn_save.setEnabled(self.scheduler_dirty)
        self.btn_reload.setEnabled(True)
        return actions_group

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

        self.scheduler_dirty = dirty

        self.btn_save.setEnabled(
            dirty
        )

        self.dirtyChanged.emit(
            dirty
        )
    def clear_selections(self) -> None:
        self.reloadRequested.emit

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
    
    