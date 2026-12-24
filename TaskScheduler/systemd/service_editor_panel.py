# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/service_editor_panel.py
Description: Editor panel for systemd service unit configuration.
"""
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PythonTools.gui import adjust_plain_text_height

from .gui import RESOURCE_DEFINITIONS, SERVICE_OPTION_DEFINITIONS, ServiceParameterEditor
from .models import SystemdServiceUnit

SERVICE_TYPE_TOOLTIPS = {
    "simple": (
        "Starts the service process without waiting for "
        "execution or readiness confirmation."
    ),
    "exec": (
        "Waits until the service executable has been "
        "successfully invoked."
    ),
    "oneshot": (
        "Runs one or more commands sequentially and waits "
        "for them to complete.\n"
        "Recommended for scheduled scripts and maintenance tasks."
    ),
    "forking": (
        "Expects the service to fork into the background.\n"
        "Typically used by traditional daemon processes."
    ),
    "notify": (
        "Waits for the service to explicitly notify systemd "
        "that startup has completed."
    ),
    "dbus": (
        "Considers startup complete when the configured "
        "D-Bus name is acquired."
    ),
    "idle": (
        "Delays execution until other pending systemd jobs "
        "have been dispatched."
    ),
}


class ServiceEditorPanel(QWidget):
    """
    Editor for the configuration represented by SystemdServiceUnit.

    Does not read, write, enable, or start systemd units.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self._service: SystemdServiceUnit | None = None
        self._previous_service_type = "simple"
        self.build_ui()

    def build_ui(self) -> None:
        main = QVBoxLayout(self)

        # ------------------------------------------------------------
        # Service Configuration
        # ------------------------------------------------------------
        service_group = QGroupBox("Service Configuration")
        service_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )
        service_layout = QFormLayout(service_group)

        self.type_combo = QComboBox()

        for service_type, tooltip in SERVICE_TYPE_TOOLTIPS.items():
            self.type_combo.addItem(service_type)

            index = self.type_combo.count() - 1

            self.type_combo.setItemData(
                index,
                tooltip,
                Qt.ItemDataRole.ToolTipRole,
            )

        self.type_combo.setToolTip(
            "Select the systemd service execution type."
        )

        self.exec_start_stack = QStackedWidget()

        self.exec_start_single = QLineEdit()
        self.exec_start_single.setPlaceholderText(
            "Command to execute"
        )

        self.exec_start_multi = QPlainTextEdit()
        self.exec_start_multi.setPlaceholderText(
            "One command per line"
        )
        self.exec_start_multi.textChanged.connect(
            self._adjust_exec_start_height
        )

        self.exec_start_stack.addWidget(self.exec_start_single)
        self.exec_start_stack.addWidget(self.exec_start_multi)
        # Default service type is simple
        self.exec_start_stack.setCurrentWidget(
            self.exec_start_single
        )

        self.exec_start_stack.setFixedHeight(28)

        self.exec_start_stack.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.working_directory_edit = QLineEdit()
        self.working_directory_edit.setPlaceholderText(
            "/home/user"
        )

        self.user_edit = QLineEdit()
        self.group_edit = QLineEdit()

        service_layout.addRow("Type:", self.type_combo)
        service_layout.addRow(
            "ExecStart:",
            self.exec_start_stack,
        )
        service_layout.addRow(
            "WorkingDirectory:",
            self.working_directory_edit,
        )
        service_layout.addRow("User:", self.user_edit)
        service_layout.addRow("Group:", self.group_edit)

        main.addWidget(service_group)

        # ------------------------------------------------------------
        # Service Parameter Tabs
        # ------------------------------------------------------------

        self.parameter_tabs = QTabWidget()

        self.service_options_editor = ServiceParameterEditor(
            SERVICE_OPTION_DEFINITIONS,
            self,
        )

        self.resource_editor = ServiceParameterEditor(
            RESOURCE_DEFINITIONS,
            self,
        )

        self.parameter_tabs.addTab(
            self.service_options_editor,
            "Service Options",
        )

        self.parameter_tabs.addTab(
            self.resource_editor,
            "Resource Management",
        )

        main.addWidget(self.parameter_tabs)

        # ------------------------------------------------------------
        # Environment
        # ------------------------------------------------------------
        environment_group = QGroupBox("Environment")
        environment_layout = QVBoxLayout(environment_group)
        environment_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )

        self.environment_edit = QPlainTextEdit()
        self.environment_edit.setPlaceholderText(
            "NAME=value\nANOTHER=value"
        )
        self.environment_edit.textChanged.connect(
            self._adjust_environment_height
        )

        # ------------------------------------------------------------
        # Service Configuration Tooltips
        # ------------------------------------------------------------

        self.exec_start_single.setToolTip(
            "Command executed when the service starts.\n\n"
            "Use an absolute executable path.\n"
            "Example:\n"
            "/usr/bin/python3 /usr/local/bin/backup.py"
        )

        self.exec_start_multi.setToolTip(
            "Commands executed sequentially by a Type=oneshot service.\n\n"
            "Enter one ExecStart command per line.\n"
            "Each command must complete before the next begins.\n\n"
            "Example:\n"
            "/usr/local/bin/prepare.sh\n"
            "/usr/local/bin/backup.sh"
        )

        self.working_directory_edit.setToolTip(
            "Working directory used when executing the service.\n\n"
            "Equivalent to WorkingDirectory= in the service unit.\n"
            "Leave empty to use systemd's default.\n\n"
            "Example: /var/lib/backups"
        )

        self.user_edit.setToolTip(
            "User account under which the service executes.\n\n"
            "Equivalent to User=.\n"
            "Leave empty to use the systemd manager's default user.\n\n"
            "Example: backup"
        )

        self.group_edit.setToolTip(
            "Primary group under which the service executes.\n\n"
            "Equivalent to Group=.\n"
            "Leave empty to use the default group associated with the user.\n\n"
            "Example: backup"
        )

        # Establish initial height before editing
        self._adjust_environment_height()

        environment_layout.addWidget(self.environment_edit)

        main.addWidget(environment_group)

        self.type_combo.currentTextChanged.connect(
            self._service_type_changed
        )
        self._service_type_changed(
            self.type_combo.currentText()
        )
        main.addStretch()

    def set_service(
        self,
        service: SystemdServiceUnit,
    ) -> None:
        """
        Populate controls from an existing service unit.
        """

        self._service = service

        previous = self.type_combo.blockSignals(True)

        try:
            service_type = service.type or "simple"

            self.type_combo.setCurrentText(service_type)

            commands = service.exec_start

            self.exec_start_single.setText(
                commands[0] if commands else ""
            )

            self.exec_start_multi.setPlainText(
                "\n".join(commands)
            )

        finally:
            self.type_combo.blockSignals(previous)

        self._previous_service_type = self.type_combo.currentText()

        if self._previous_service_type == "oneshot":
            self.exec_start_stack.setCurrentWidget(
                self.exec_start_multi
            )
            self._adjust_exec_start_height()
        else:
            self.exec_start_stack.setCurrentWidget(
                self.exec_start_single
            )
            self.exec_start_stack.setFixedHeight(28)

        self.working_directory_edit.setText(
            str(service.working_directory)
            if service.working_directory
            else ""
        )

        self.user_edit.setText(service.user or "")
        self.group_edit.setText(service.group or "")

        # ------------------------------------------------------------
        # Resource Management
        # ------------------------------------------------------------

        resources = {
            "Nice": service.nice,
            "CPUWeight": service.cpu_weight,
            "IOWeight": service.io_weight,
            "MemoryMax": service.memory_max,
        }

        self.resource_editor.set_values({
            directive: str(value)
            for directive, value in resources.items()
            if value is not None
        })

        # ------------------------------------------------------------
        # Service Options
        # ------------------------------------------------------------

        options = {
            "Restart": service.restart,
            "RestartSec": service.restart_sec,
            "TimeoutStartSec": service.timeout_start_sec,
            "RuntimeMaxSec": service.runtime_max_sec,
            "StandardOutput": service.standard_output,
            "StandardError": service.standard_error,
            "ExecStartPre": service.exec_start_pre,
            "ExecStartPost": service.exec_start_post,
        }

        self.service_options_editor.set_values({
            directive: value
            for directive, value in options.items()
            if value is not None and value != []
        })

        self.environment_edit.setPlainText(
            "\n".join(
                f"{name}={value}"
                for name, value in service.environment.items()
            )
        )
        
    def get_service(self) -> SystemdServiceUnit:
        """
        Return service configuration from the editor.

        Preserve existing metadata and unsupported directives.
        """

        # ------------------------------------------------------------
        # ExecStart
        # ------------------------------------------------------------
        if self.type_combo.currentText() == "oneshot":
            commands = [
                line.strip()
                for line in self.exec_start_multi.toPlainText().splitlines()
                if line.strip()
            ]
        else:
            command = self.exec_start_single.text().strip()
            commands = [command] if command else []

        # ------------------------------------------------------------
        # Environment
        # ------------------------------------------------------------
        environment: dict[str, str] = {}

        for line in self.environment_edit.toPlainText().splitlines():
            line = line.strip()

            if not line:
                continue

            if "=" not in line:
                raise ValueError(
                    f"Invalid environment assignment: {line}"
                )

            name, value = line.split("=", 1)
            name = name.strip()

            if not name:
                raise ValueError(
                    "Environment variable name cannot be empty."
                )

            environment[name] = value

        # ------------------------------------------------------------
        # Working Directory
        # ------------------------------------------------------------
        working_directory = (
            self.working_directory_edit.text().strip()
        )

        working_directory_path = (
            Path(working_directory)
            if working_directory
            else None
        )

        # ------------------------------------------------------------
        # Resource Management
        # ------------------------------------------------------------

        nice_value = self.resource_editor.get_scalar("Nice")
        cpu_value = self.resource_editor.get_scalar("CPUWeight")
        io_value = self.resource_editor.get_scalar("IOWeight")

        nice = int(nice_value) if nice_value is not None else None
        cpu_weight = int(cpu_value) if cpu_value is not None else None
        io_weight = int(io_value) if io_value is not None else None

        memory_max = self.resource_editor.get_scalar("MemoryMax")

        # ------------------------------------------------------------
        # Service Options
        # ------------------------------------------------------------

        restart = self.service_options_editor.get_scalar("Restart")
        restart_sec = self.service_options_editor.get_scalar("RestartSec")
        timeout_start_sec = self.service_options_editor.get_scalar(
            "TimeoutStartSec"
        )
        runtime_max_sec = self.service_options_editor.get_scalar(
            "RuntimeMaxSec"
        )
        standard_output = self.service_options_editor.get_scalar(
            "StandardOutput"
        )
        standard_error = self.service_options_editor.get_scalar(
            "StandardError"
        )
        exec_start_pre = self.service_options_editor.get_commands(
            "ExecStartPre"
        )

        exec_start_post = self.service_options_editor.get_commands(
            "ExecStartPost"
        )
                
        # ------------------------------------------------------------
        # Existing Service
        # ------------------------------------------------------------
        if self._service is not None:
            return replace(
                self._service,
                type=self.type_combo.currentText(),
                exec_start=commands,
                working_directory=working_directory_path,
                user=self.user_edit.text().strip() or None,
                group=self.group_edit.text().strip() or None,
                environment=environment,
                nice=nice,
                cpu_weight=cpu_weight,
                io_weight=io_weight,
                memory_max=memory_max,
                restart=restart,
                restart_sec=restart_sec,
                timeout_start_sec=timeout_start_sec,
                runtime_max_sec=runtime_max_sec,
                standard_output=standard_output,
                standard_error=standard_error,
                exec_start_pre=exec_start_pre,
                exec_start_post=exec_start_post,
            )

        # ------------------------------------------------------------
        # New Service
        # ------------------------------------------------------------
        return SystemdServiceUnit(
            name="",
            fragment_path=Path(),
            description=None,
            type=self.type_combo.currentText(),
            exec_start=commands,
            working_directory=working_directory_path,
            user=self.user_edit.text().strip() or None,
            group=self.group_edit.text().strip() or None,
            environment=environment,
            nice=nice,
            cpu_weight=cpu_weight,
            io_weight=io_weight,
            memory_max=memory_max,
            restart=restart,
            restart_sec=restart_sec,
            timeout_start_sec=timeout_start_sec,
            runtime_max_sec=runtime_max_sec,
            standard_output=standard_output,
            standard_error=standard_error,
            exec_start_pre=exec_start_pre,
            exec_start_post=exec_start_post,
        )
    def _service_type_changed(self, service_type: str) -> None:

        previous_type = getattr(
            self,
            "_previous_service_type",
            "simple",
        )

        if service_type == previous_type:
            return

        if service_type == "oneshot":

            command = self.exec_start_single.text().strip()

            if command:
                self.exec_start_multi.setPlainText(command)

            self.exec_start_stack.setCurrentWidget(
                self.exec_start_multi
            )

            self._adjust_exec_start_height()

        else:

            commands = self._get_multiline_commands()

            if previous_type == "oneshot":

                if len(commands) > 1:
                    QMessageBox.warning(
                        self,
                        "Multiple Commands",
                        (
                            "This service contains multiple commands.\n\n"
                            "Only Type=oneshot supports multiple "
                            "ExecStart commands.\n\n"
                            "Reduce the command list to one before "
                            "changing the service type."
                        ),
                    )

                    self.type_combo.blockSignals(True)
                    self.type_combo.setCurrentText("oneshot")
                    self.type_combo.blockSignals(False)

                    return

                self.exec_start_single.setText(
                    commands[0] if commands else ""
                )

            self.exec_start_stack.setCurrentWidget(
                self.exec_start_single
            )

            self.exec_start_stack.setFixedHeight(28)

        self._previous_service_type = service_type
    def _get_multiline_commands(self) -> list[str]:
        return [
            line.strip()
            for line in self.exec_start_multi.toPlainText().splitlines()
            if line.strip()
        ]                
    def _adjust_exec_start_height(self) -> None:
        """
        Resize the multiline ExecStart editor based on its commands.
        """

        adjust_plain_text_height(
            self.exec_start_multi,
            minimum_lines=1,
            maximum_lines=8,
        )

        if self.exec_start_stack.currentWidget() == self.exec_start_multi:
            self.exec_start_stack.setFixedHeight(
                self.exec_start_multi.height()
            )
    def _adjust_environment_height(self) -> None:
        """
        Resize the environment editor based on its contents.

        Display two lines when empty to accommodate examples.
        """
        has_content = bool(
            self.environment_edit.toPlainText().strip()
        )

        adjust_plain_text_height(
            self.environment_edit,
            minimum_lines=1 if has_content else 2,
            maximum_lines=8,
        )
    