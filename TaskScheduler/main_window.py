# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-05-16
 Modified: 2027-01-02
 File: taskscheduler/ui/main_window.py
 Version: 1.0.1
 Description: Main Window Orchestrator (Cleaned)
"""

import getpass
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDockWidget,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStackedWidget,
    QWidget,
)
from PythonTools.gui import ArchiveBrowserDialog, CommandConsole, QtLoggerMixin, center_on_active_monitor
from PythonTools.sessions import BaseSession, LocalSession
from PythonTools.system.systemd import validate_timespan

from TaskScheduler import PROJECTNAME, VERSION

from .cron import CronEntry
from .environment import (
    EnvironmentVariable,
)
from .helpers import distro
from .logic import CronManager, HostManager, SystemdManager, UserManager
from .models import ExecutionScope, Staging
from .services import UserDiscoveryService
from .ui.widgets import (
    DashboardWidget,
    SidebarWidget,
    icon,
)
from .views import CronView, SystemdView


class MainWindow(QMainWindow, QtLoggerMixin):
    request_close = Signal()

    def __init__(self, config: dict, logctx: dict | None = None):
        super().__init__()

        self._init_logger(logctx, "GUI", PROJECTNAME)
        self.logger.info("MainWindow Initialized.")
        self.logctx = logctx
        self.config = config
        # --- State ---
        self.cron_rows: list[CronEntry] = []
        self.environment_rows: list[EnvironmentVariable] = []
        self.active_editor: str | None = None
        self.active_session: BaseSession = LocalSession(logger=self.logger)
        self.active_view = "dashboard"
        self.remote_mode = False
        self.active_host = ""
        self.systemd_dirty = False
        # --- Unified scheduling state ---
        self.staging = Staging()

        # --- Config ---
        self.config = config or {}
        self.mode = self.config.get("mode")
        self.features = self.config.get("features", {})
        self.distro = self.config.get("distro", {})

        # --- Capability Flags ---
        self.can_view_cron = self.features.get("cron", {}).get(
            "enabled", False
        ) and distro.supports_cron(self.distro)
        self.can_view_systemd = self.features.get("systemd", {}).get(
            "enabled", False
        ) and distro.supports_systemd(self.distro)
        self.can_view_env = self.features.get("env_manager", {}).get(
            "enabled", False
        ) and distro.supports_env(self.distro)

        # --- Managers ---
        self.cron_manager = CronManager(
            config=self.config,
            logctx=self.logctx
        )
        self.host_manager = HostManager()
        self.user_manager = UserManager()
        self.systemd_manager = SystemdManager(
            config=self.config,
            logctx=self.logctx
        )

        # --- Services ---
        self.user_service = UserDiscoveryService(
            user_config=self.distro.get("user", {}), logctx=self.logctx
        )
        # --- Active User ---
        users = self.user_manager.get_users()
        active_user = users[0] if users else getpass.getuser()
        self.active_scope: ExecutionScope = ExecutionScope(
            scope="user",
            user=active_user,
            host="localhost",
            needs_sudo=(active_user != getpass.getuser())
        )

        # --- Icons ---
        self.icon_dashboard = icon("dashboard.svg")
        self.icon_systemd_user = icon("systemd-user.svg")
        self.icon_systemd_system = icon("systemd-system.svg")
        self.icon_cron = icon("cron.svg")
        self.icon_env = icon("env.svg")
        self.icon_close = icon("exit.svg")
        self.icon_settings = icon("settings.svg")
        self.icon_reload = icon("refresh.svg")
        self.icon_help = icon("help.svg")
        self.icon_about = icon("about.svg")
        self.icon_logs = icon("logs.svg")

        # --- Window Setup ---
        title = f"{PROJECTNAME} v{VERSION}"
        if self.mode != "production":
            title += f" — {self.mode}"
        self.setWindowTitle(title)
        self.resize(1100, 700)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowCloseButtonHint)
        self.statusBar().showMessage("Ready")
        self.request_close.connect(self.handle_close_request)

        # --- Build UI ---
        self._build_ui()
        # --- Actions + Signals ---
        self._create_actions()
        self._wire_signals()

        # --- Initial Dashboard Refresh ---
        self.refresh_dashboard()
        center_on_active_monitor(self)
        self.logger.info("MainWindow UI constructed Successfully.")

        self._last_heartbeat = time.monotonic()

        self._heartbeat_timer = QTimer(self)
        self._heartbeat_timer.setInterval(250)
        self._heartbeat_timer.timeout.connect(
            self._check_event_loop
        )
        self._heartbeat_timer.start()

    # ============================================================
    # UI Construction
    # ============================================================
    def _build_ui(self):
        menubar = self.menuBar()

        # Menus
        self.menu_file = menubar.addMenu("&File")
        self.menu_tasks = menubar.addMenu("&Tasks")
        self.menu_view = menubar.addMenu("&View")
        self.menu_help = menubar.addMenu("&Help")

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sidebar
        self._create_sidebar()

        dock = QDockWidget("Sidebar", self)
        dock.setWidget(self.sidebar)
        dock.setTitleBarWidget(QWidget())
        dock.setFeatures(QDockWidget.NoDockWidgetFeatures)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)

        # Main Stack
        self.stack = QStackedWidget()

        # Dashboard
        self.dashboard = DashboardWidget(self, config=self.config, logctx=self.logctx)
        self.dashboard.set_capabilities(
            cron=self.can_view_cron,
            systemd=self.can_view_systemd,
        )
        self.stack.addWidget(self.dashboard)

        # Systemd placeholder
        self.systemd_view = SystemdView(
            config=self.config,
            logctx=self.logctx,
            staging=self.staging,
        )
        self.stack.addWidget(
            self.systemd_view
        )

        # Cron Table
        self.cron_view = CronView(
            config=self.config,
            logctx=self.logctx,
        )
        self.stack.addWidget(self.cron_view)

        splitter.addWidget(self.stack)
        self.setCentralWidget(splitter)

        # View Indexes
        self.VIEW_DASHBOARD = 0
        self.VIEW_SYSTEMD = 1
        self.VIEW_CRON = 2

        self.logger.info("MainWindow UI built successfully.")
    # ============================================================
    # Actions
    # ============================================================
    def _create_actions(self):
        # File
        self.act_settings = QAction(self.icon_settings, "Settings", self)
        self.act_reload = QAction(self.icon_reload, "Reload All", self)
        self.act_exit = QAction(self.icon_close, "Exit", self)
        self.menu_file.addAction(self.act_settings)
        self.menu_file.addAction(self.act_reload)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_exit)

        # Tasks
        self.act_view_systemd = QAction(self.icon_systemd_user, "Systemd Tasks", self)
        self.menu_tasks.addAction(self.act_view_systemd)
        self.act_view_systemd.setEnabled(self.can_view_systemd)

        self.act_view_cron = QAction(self.icon_cron, "Cron Jobs", self)
        self.menu_tasks.addAction(self.act_view_cron)
        self.act_view_cron.setEnabled(self.can_view_cron)

        # View
        self.act_view_dashboard = QAction(self.icon_dashboard, "Dashboard", self)
        self.menu_view.addAction(self.act_view_dashboard)

        # Logs submenu
        self.menu_logs = self.menu_view.addMenu("Logs")
        self.menu_logs.addAction(QAction(self.icon_logs, "TaskScheduler Logs", self))
        self.menu_logs.addAction(QAction(self.icon_logs, "Cron Logs", self))
        self.menu_logs.addAction(QAction(self.icon_logs, "Systemd Logs", self))

        # Help
        self.act_about = QAction(self.icon_about, "About", self)
        self.act_docs = QAction(self.icon_help, "Documentation", self)
        self.menu_help.addAction(self.act_about)
        self.menu_help.addAction(self.act_docs)
    # ============================================================
    # Signals
    # ============================================================
    def _wire_signals(self):
        # File
        self.act_exit.triggered.connect(self.close)
        self.act_reload.triggered.connect(self.refresh_dashboard)
        self.act_settings.triggered.connect(self.open_settings_dialog)

        # Tasks
        self.cron_view.reloadRequested.connect(self.load_cron)
        #self.cron_view.saveRequested.connect(self.save_cron_jobs)
        self.cron_view.cron_panel.runRequested.connect(self.run_selected_cron_job)
        self.cron_view.historyRequested.connect(
            self.load_cron_history
        )
        self.systemd_view.cron_panel.runRequested.connect(self.run_selected_cron_job)
        self.systemd_view.action_panel.reloadRequested.connect(
            self.reload_schedules
        )
        #self.systemd_view.action_panel.saveRequested.connect(self.save_cron_jobs)
        self.systemd_view.action_panel.historyRequested.connect(
            self.load_cron_history
        )
        self.systemd_view.validationRequested.connect(
            self.validate_systemd_calendar
        )

        self.systemd_view.timespan_validator = (
            self.validate_systemd_timespan
        )

        self.act_view_systemd.triggered.connect(lambda: self.show_view("systemd"))
        self.act_view_cron.triggered.connect(lambda: self.show_view("cron"))

        # View
        self.act_view_dashboard.triggered.connect(lambda: self.show_view("dashboard"))

        # Help
        self.act_about.triggered.connect(self.show_about_dialog)
        self.act_docs.triggered.connect(self.open_docs_page)

        # Sidebar
        self.sidebar.userChanged.connect(self.on_user_changed)

        self.menu_tasks.aboutToShow.connect(
            lambda: self.menu_tasks.update()
        )

        self.menu_view.aboutToShow.connect(
            lambda: self.menu_view.update()
        )

    # ============================================================
    # View Switching
    # ============================================================
    def show_view(self, view: str):
        self.active_view = view

        match view:
            case "dashboard":
                self.refresh_dashboard()
                self.stack.setCurrentIndex(self.VIEW_DASHBOARD)

            case "systemd":
                self.stack.setCurrentIndex(
                    self.VIEW_SYSTEMD
                )

                if not self.staging.dirty:
                    self.load_systemd()

                self.active_editor = "systemd"
                self.systemd_view.show_history(
                    self.active_scope.user
                )

            case "cron":
                self.load_cron()

    # ============================================================
    # Cron View
    # ============================================================
    def load_cron(self):
        scope = self.active_scope

        if scope.scope == "user":
            self.cron_rows, self.environment_rows = (
                self.cron_manager.load_user_cron(
                    user=scope.user,
                    session=self.active_session,
                    needs_sudo=scope.needs_sudo,
                )
            )
        else:
            self.cron_rows = self.cron_manager.load_system_cron()

        self.cron_view.set_dirty(False)

        self.cron_view.populate(
            tasks=self.cron_rows,
            variables=self.environment_rows,
        )
        self.update_cron_previous_button()

        self.cron_view_selection()
        self.stack.setCurrentIndex(self.VIEW_CRON)
        self.active_editor = "cron"
    def update_cron_previous_button(self):

        archives = self.cron_manager.get_archives(
            self.active_scope.user
        )

        self.cron_view.btn_previous.setEnabled(
            len(archives) > 0
        )
    def load_cron_history(self):

        archives = self.cron_manager.get_archives(self.active_scope.user)

        if not archives:

            QMessageBox.information(
                self,
                "Previous Crontabs",
                "No archived crontabs were found."
            )

            return

        dialog = ArchiveBrowserDialog(
            archive_manager=self.cron_manager.archive_manager,
            archives=archives,
            parent=self,
        )

        if not dialog.exec():
            return

        archive = dialog.selected_archive

        if archive is None:
            return

        cron_rows, environment_rows = (
            self.cron_manager.load_archive(
                archive
            )
        )

        self.cron_rows = cron_rows
        self.environment_rows = environment_rows

        self.cron_view.populate(
            tasks=cron_rows,
            variables=environment_rows,
        )

        self.cron_view.set_dirty(True)

        self.statusBar().showMessage(
            f"Loaded archive: {archive.filename}"
        )

    # ============================================================
    # Dashboard Refresh
    # ============================================================
    def refresh_dashboard(self):
        scope = self.active_scope

        self.cron_rows, self.environment_rows = (
            self.cron_manager.load_user_cron(
                user=scope.user,
                session=self.active_session,
                needs_sudo=scope.needs_sudo,
            )
        )
        self.dashboard.set_cron_tasks(self.cron_rows)

        systemd_rows = self.systemd_manager.load_timers(
            session=self.active_session,
            scope=self.active_scope,
        )
        self.dashboard.set_systemd_tasks(systemd_rows)

    # ============================================================
    # Sidebar Callbacks
    # ============================================================
    def on_user_changed(self, user: str):
        self.active_scope.user = user
        self.active_scope.needs_sudo = ( user != getpass.getuser())

        if self.active_view == "cron" and self.active_scope.scope == "user":
            self.load_cron()
        elif self.active_view == "dashboard":
            self.refresh_dashboard()
    # ============================================================
    # Cron CRUD (stubs)
    # ============================================================
    def save_cron_jobs(self):

        if self.active_editor == "systemd":

            if not self.systemd_view.cron_dirty:
                return

            cron_rows = self.systemd_view.cron_rows
            environment_rows = self.systemd_view.environment_rows

        else:

            if not self.cron_view.scheduler_dirty:
                return

            cron_rows = self.cron_view.cron_rows
            environment_rows = self.cron_view.environment_rows

        success, message = self.cron_manager.save_crontab(
            scope=self.active_scope,
            cron_rows=cron_rows,
            environment_rows=environment_rows,
            session=self.active_session,
        )

        if not success:
            QMessageBox.critical(
                self,
                "Crontab Installation Failed",
                message,
            )
            return

        if self.active_editor == "systemd":
            self.systemd_view.clear_cron_dirty()
        else:
            self.cron_view.set_dirty(False)

        self.statusBar().showMessage(message)

    # ============================================================
    # Systemd CRUD (stubs)
    # ============================================================
    def reload_schedules(self) -> None:
        """Reload schedules only when no changes are staged."""

        if self.staging.dirty:
            QMessageBox.warning(
                self,
                "Pending Changes",
                (
                    "There are pending schedule changes.\n\n"
                    "Install or discard them before reloading."
                ),
            )
            return

        self.load_systemd()
    def load_systemd(self):
        scope = self.active_scope

        if scope.scope == "user":
            self.cron_rows, self.environment_rows = (
                self.cron_manager.load_user_cron(
                    user=scope.user,
                    session=self.active_session,
                    needs_sudo=scope.needs_sudo,
                )
            )
        else:
            self.cron_rows = (
                self.cron_manager.load_system_cron()
            )

        self.systemd_rows = (
            self.systemd_manager.load_timers(
                session=self.active_session,
                scope=scope,
            )
        )

        self.systemd_view.populate(
            cron_tasks=self.cron_rows,
            environment_variables=self.environment_rows,
            systemd_timers=self.systemd_rows,
        )
        self.systemd_view.clear_cron_dirty()
        self.systemd_view.clear_systemd_dirty()

        self.stack.setCurrentIndex(
            self.VIEW_SYSTEMD
        )
        self.sidebar.btn_convert.setVisible(True)
        self.active_editor = "systemd"

    def new_systemd_task(self):
        self.logger.info("new_systemd_task() placeholder")

    def edit_systemd_task(self):
        self.logger.info("edit_systemd_task() placeholder")

    def delete_systemd_task(self):
        self.logger.info("delete_systemd_task() placeholder")

    def refresh_systemd_tasks(self):
        self.systemd_dirty = False
        self.logger.info("refresh_systemd_tasks() placeholder")

    # ============================================================
    # Misc
    # ============================================================
    def handle_close_request(self):
        self.close()

    def closeEvent(self, event):
        reply = QMessageBox.question(
            self,
            "Exit TimerDeck",
            "Are you sure you want to exit TimerDeck?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.logger.info("Closed Main Window")
            event.accept()
        else:
            event.ignore()

    def open_settings_dialog(self):
        self.logger.info("Settings dialog placeholder")

    def show_about_dialog(self):
        self.logger.info("About dialog placeholder")

    def open_docs_page(self):
        self.logger.info("Docs page placeholder")

    def set_scope(self, scope: ExecutionScope):
        self.active_scope = scope
        self.systemd_manager.set_scope(scope)
        icon = self.icon_systemd_user if scope.scope == "user" else self.icon_systemd_system
        self.act_view_systemd.setIcon(icon)
        self.statusBar().showMessage(f"Scope changed to: {scope.scope.capitalize()}")

    def _create_sidebar(self):

        users = self.user_service.get_users()

        self.sidebar = SidebarWidget(
            users=users,
            hosts=self.host_manager.get_hosts(),
            config=self.config,
            logctx=self.logctx,
        )
        self.active_scope.user = self.sidebar.user_selector.currentText() or self.active_scope.user

    def cron_view_selection(self):
        #
        # Task selection
        #
        self.cron_view.cron_table.clearSelection()
        self.cron_view.cron_table.clearFocus()

        #
        # Environment selection
        #
        self.cron_view.environment_table.clearSelection()
        self.cron_view.environment_table.clearFocus()

        #
        # Button state
        #
        self.cron_view.update_environment_buttons()
        self.cron_view.update_task_buttons()

    def run_selected_cron_job(self):
        if self.sender() == self.cron_view.cron_panel:
            view = self.cron_view
        elif self.sender() == self.systemd_view.cron_panel:
            view = self.systemd_view
        else:
            return
        row = view.cron_table.selected_row()
        if row < 0 or row >= len(view.cron_rows):
            return
        entry = view.cron_rows[row]
        message = f"Execute now?\n\n{entry.command}"
        if not entry.enabled:
            message = (
                "WARNING: This cron entry is disabled.\n\n"
                f"{message}"
            )
        reply = QMessageBox.question(
            self,
            "Run Task",
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.logger.info(
            f"Executing cron task manually: {entry.command}"
        )
        console = CommandConsole(
            session=self.active_session,
            parent=self,
            title="Cron Command Execution",
        )
        self._command_console = console
        console.execute(
            command=entry.command,
            use_sudo=self.active_scope.needs_sudo,
        )
        console.show()
    def validate_systemd_calendar(
        self,
        expressions: list[str],
    ) -> None:

        success, message = (
            self.systemd_manager.validate_calendar(
                expressions=expressions,
                session=self.active_session,
            )
        )

        self.systemd_view.show_validation_result(
            success,
            message,
        )

    def validate_systemd_timespan(
        self,
        value: str,
    ) -> tuple[bool, str]:
        """
        Validate a systemd duration using the active session.
        """
        return validate_timespan(
            self.active_session,
            value,
        )

    def _check_event_loop(self):
        now = time.monotonic()

        elapsed = now - self._last_heartbeat
        self._last_heartbeat = now

        if elapsed > 0.75:
            print(
                f"DEBUG: Qt event loop delayed "
                f"{elapsed:.3f} seconds"
            )
