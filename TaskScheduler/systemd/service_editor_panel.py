# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/service_editor_panel.py
Description: Editor panel for systemd service unit configuration.
"""

from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .models import SystemdServiceUnit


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
        # Unit Configuration
        # ------------------------------------------------------------
        unit_group = QGroupBox("Service Unit")
        unit_layout = QFormLayout(unit_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("example.service")

        self.description_edit = QLineEdit()

        unit_layout.addRow("Name:", self.name_edit)
        unit_layout.addRow("Description:", self.description_edit)

        main.addWidget(unit_group)

        # ------------------------------------------------------------
        # Service Configuration
        # ------------------------------------------------------------
        service_group = QGroupBox("Service Configuration")
        service_layout = QFormLayout(service_group)

        self.type_combo = QComboBox()
        self.type_combo.addItems([
            "simple",
            "exec",
            "oneshot",
            "forking",
            "notify",
            "dbus",
            "idle",
        ])

        self.exec_start_stack = QStackedWidget()

        self.exec_start_single = QLineEdit()
        self.exec_start_single.setPlaceholderText(
            "Command to execute"
        )

        self.exec_start_multi = QPlainTextEdit()
        self.exec_start_multi.setPlaceholderText(
            "One command per line"
        )

        self.exec_start_stack.addWidget(self.exec_start_single)
        self.exec_start_stack.addWidget(self.exec_start_multi)
        self.exec_start_single.setFixedHeight(28)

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
        # Environment
        # ------------------------------------------------------------
        environment_group = QGroupBox("Environment")
        environment_layout = QVBoxLayout(environment_group)

        self.environment_edit = QPlainTextEdit()
        self.environment_edit.setPlaceholderText(
            "NAME=value\nANOTHER=value"
        )
        self.environment_edit.setMinimumHeight(100)

        environment_layout.addWidget(self.environment_edit)

        main.addWidget(environment_group)

        main.addStretch()
        self.type_combo.currentTextChanged.connect(
            self._service_type_changed
        )
        self._service_type_changed(
            self.type_combo.currentText()
        )

    def set_service(
        self,
        service: SystemdServiceUnit,
    ) -> None:
        """
        Populate controls from an existing service unit.
        """

        self._service = service

        self.name_edit.setText(service.name)
        self.description_edit.setText(
            service.description or ""
        )

        self.type_combo.setCurrentText(
            service.type or "simple"
        )

        commands = service.exec_start

        self.exec_start_single.setText(
            commands[0] if commands else ""
        )

        self.exec_start_multi.setPlainText(
            "\n".join(commands)
        )
        previous = self.type_combo.blockSignals(True)

        try:
            self.type_combo.setCurrentText(
                service.type or "simple"
            )

            commands = service.exec_start

            self.exec_start_single.setText(
                commands[0] if commands else ""
            )

            self.exec_start_multi.setPlainText(
                "\n".join(commands)
            )

        finally:
            self.type_combo.blockSignals(previous)
    
        self._service_type_changed(
            self.type_combo.currentText()
        )

        self.working_directory_edit.setText(
            str(service.working_directory)
            if service.working_directory
            else ""
        )

        self.user_edit.setText(service.user or "")
        self.group_edit.setText(service.group or "")

        self.environment_edit.setPlainText(
            "\n".join(
                f"{name}={value}"
                for name, value in service.environment.items()
            )
        )
        self._previous_service_type = self.type_combo.currentText()

        if self._previous_service_type == "oneshot":
            self.exec_start_stack.setCurrentWidget(
                self.exec_start_multi
            )
            self.exec_start_stack.setFixedHeight(120)
        else:
            self.exec_start_stack.setCurrentWidget(
                self.exec_start_single
            )
            self.exec_start_stack.setFixedHeight(28)
    
    def get_service(self) -> SystemdServiceUnit:
        """
        Return service configuration from the editor.

        Preserve existing metadata and unsupported directives.
        """

        if self.type_combo.currentText() == "oneshot":
            commands = [
                line.strip()
                for line in self.exec_start_multi.toPlainText().splitlines()
                if line.strip()
            ]
        else:
            command = self.exec_start_single.text().strip()
            commands = [command] if command else []
    
        environment = {}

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

        working_directory = (
            self.working_directory_edit.text().strip()
        )

        if self._service is not None:
            return replace(
                self._service,
                name=self.name_edit.text().strip(),
                description=self.description_edit.text().strip() or None,
                type=self.type_combo.currentText(),
                exec_start=commands,
                working_directory=(
                    Path(working_directory)
                    if working_directory
                    else None
                ),
                user=self.user_edit.text().strip() or None,
                group=self.group_edit.text().strip() or None,
                environment=environment,
            )

        return SystemdServiceUnit(
            name=self.name_edit.text().strip(),
            fragment_path=Path(),
            description=self.description_edit.text().strip() or None,
            type=self.type_combo.currentText(),
            exec_start=commands,
            working_directory=(
                Path(working_directory)
                if working_directory
                else None
            ),
            user=self.user_edit.text().strip() or None,
            group=self.group_edit.text().strip() or None,
            environment=environment,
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

            self.exec_start_stack.setFixedHeight(120)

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
