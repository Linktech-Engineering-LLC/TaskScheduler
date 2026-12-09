# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-25
 Modified: 2026-12-09
 File: taskscheduler/ui/widgets/dashboard.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGroupBox,
    QScrollArea,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)
from PythonTools.gui import QtLoggerMixin

from TaskScheduler import PROJECTNAME

from ...helpers import populate_row, table
from ...models import EnvironmentViewModel, SchedulerCapabilities

class DashboardTableGroup(QGroupBox):
    table: QTableWidget

    def __init__(
        self,
        title: str,
        table: QTableWidget,
    ):
        super().__init__(title)
        self.table = table
class DashboardWidget(QWidget, QtLoggerMixin):
    def __init__(
        self, parent=None, config: dict | None = None, logctx: dict | None = None
    ):
        super().__init__(parent)
        self.cron_enable = False
        self.systemd_enable = False
        self.env_enabled = False
        self.logctx = logctx
        if self.logctx:
            self._init_logger(logctx, "DASHBOARD", PROJECTNAME)
            self.logger.info("DashboardWidget Initialized.")

        self.config = config or {}

        self.env = self.config.get("environment") or {}
        self.distro = self.config.get("distro") or {}
        self.features = self.config.get("features") or {}
        self.mode = self.config.get("mode") or "unknown"

        missing = []
        if not self.env:
            missing.append("environment")
        if not self.distro:
            missing.append("distro")
        if not self.features:
            missing.append("features")
        if self.mode == "unknown":
            missing.append("mode")

        if missing:
            self.logger.warning(f"Dashboard config missing or null keys: {missing}")
        elif self.logctx and self.logctx.get("level") == "DEBUG":
            self.logger.debug(f"distro: {self.distro}")
            self.logger.debug(f"features: {self.features}")

        self.scheduler_caps = SchedulerCapabilities(
            self.env, self.distro, self.features
        )
        self.env_vm = EnvironmentViewModel(self.env, self.distro, self.mode)

        layout = QVBoxLayout(self)
        layout.setSpacing(20)

        # --- Cron Tasks ---
        self.cron_table = self._create_dashboard_table(
            "Cron Tasks",
            "cron",
        )
        self.cron_table
        layout.addWidget(self.cron_table)

        # --- Systemd Tasks ---
        self.systemd_table = self._create_dashboard_table(
            "Systemd Tasks",
            "systemd",
        )
        self.systemd_table
        layout.addWidget(self.systemd_table)

        # --- Environment Variables ---
        self.env_table = self._create_dashboard_table(
            "Environment Variables",
            "env_manager"
        )
        self.env_table
        layout.addWidget(self.env_table)
        self.finalize_logging_wrappers()

    # ---------------------------------------------------------
    # Helper: Create a titled table inside a scrollable QGroupBox
    # ---------------------------------------------------------
    def _create_dashboard_table(
        self,
        title: str,
        feature: str,
    ):
        cfg = self.features.get(feature, {})

        columns = cfg.get(
            "dashboard_columns",
            cfg.get("columns", [])
        )

        return self._make_table(
            title=title,
            cfg=cfg,
            columns=columns,
        )
    
    def _make_table(
            self,
            title: str,
            cfg: dict,
            columns: list[str] | None = None,
    ):

        table_widget = QTableWidget()
        group = DashboardTableGroup(title, table_widget)

        table.apply_table_structure(
            table_widget,
            cfg,
            columns,
        )
        table_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(table_widget)

        layout = QVBoxLayout(group)
        layout.addWidget(scroll)
        self.logger.debug(
            f"selectionMode={table_widget.selectionMode()}"
        )

        self.logger.debug(
            f"selectionBehavior={table_widget.selectionBehavior()}"
        )

        group.table = table_widget

        return group

    # ---------------------------------------------------------
    # Public API: Populate Cron Tasks
    # ---------------------------------------------------------
    def set_cron_tasks(self, tasks):
        if not self.cron_enable:
            return

        table = self.cron_table.table
        table.setRowCount(0)

        cfg = self.features.get("cron", {})
        columns = cfg.get(
            "dashboard_columns",
            cfg.get("columns", [])
        )

        for row, task in enumerate(tasks):
            table.insertRow(row)

            values = {
                "Schedule": task.schedule_string(),
                "Command": task.command,
                "Status": (
                    "Enabled" if task.enabled else "Disabled"
                ),
                "Comment": task.comment,
            }
            populate_row(
                table,
                row,
                columns,
                values
            )
            
    # ---------------------------------------------------------
    # Public API: Populate Systemd Tasks
    # ---------------------------------------------------------
    def set_systemd_tasks(self, tasks):
        if not self.systemd_enable:
            return
        table = self.systemd_table.table
        table.setRowCount(0)
        cfg = self.features.get("systemd", {})
        columns = cfg.get(
            "dashboard_columns",
            cfg.get("columns", [])
        )

        for row, task in enumerate(tasks):
            table.insertRow(row)
            values = {
                "Timer": task.timer.name,
                "Service": task.service.name,
                "Description": task.service.description,
                "Status": "Enabled" if task.enabled else "Disabled",
            }

            populate_row(
                table,
                row,
                columns,
                values,
            )
    # ---------------------------------------------------------
    # Public API: Populate Environment Variables
    # ---------------------------------------------------------
    def set_environment_variables(self, rows):
        if not self.env_enabled:
            return

        table = self.env_table.table
        table.setRowCount(0)

        cfg = self.features.get("env_manager", {})

        columns = cfg.get(
            "dashboard_columns",
            cfg.get("columns", [])
        )

        for row, variable in enumerate(rows):
            table.insertRow(row)

            values = {
                "Variable": variable.variable,
                "Value": variable.value,
                "Source": variable.source.name.lower(),
            }

            populate_row(
                table,
                row,
                columns,
                values,
            )
        
    def set_capabilities(self, cron: bool, systemd: bool, env: bool):
        self.cron_enable = cron
        self.systemd_enable = systemd
        self.env_enabled = env

        self.cron_table.setVisible(cron)
        self.systemd_table.setVisible(systemd)
        self.env_table.setVisible(env)
