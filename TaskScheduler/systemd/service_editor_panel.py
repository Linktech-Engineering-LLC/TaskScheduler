# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/service_editor_panel.py
Description: Editor panel for systemd service unit configuration.
"""

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, QRegularExpression
from PySide6.QtGui import (
    QIntValidator,
    QRegularExpressionValidator,
    QValidator,
)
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
    QHBoxLayout,
    QPushButton,
    QLabel,
    QListWidget,
    QListWidgetItem,
)

from .models import SystemdServiceUnit

from PythonTools.gui import (
    adjust_plain_text_height, 
    adjust_list_widget_height
)

RESOURCE_FIELDS = [
    "Nice",
    "CPUWeight",
    "IOWeight",
    "MemoryMax",
]

RESOURCE_LABELS = {
    "Nice": "Process priority",
    "CPUWeight": "CPU allocation weight",
    "IOWeight": "I/O allocation weight",
    "MemoryMax": "Memory limit",
}

RESOURCE_TOOLTIPS = {
    "Nice": (
        "Process scheduling priority.\n"
        "Valid range: -20 to 19.\n"
        "Lower values indicate higher priority."
    ),
    "CPUWeight": (
        "Relative CPU allocation when services compete.\n"
        "Valid range: 1 to 10000.\n"
        "Default: 100."
    ),
    "IOWeight": (
        "Relative block-device I/O allocation.\n"
        "Valid range: 1 to 10000.\n"
        "Default: 100."
    ),
    "MemoryMax": (
        "Maximum memory available to the service.\n"
        "Examples: 256M, 1G, infinity.\n"
        "Exceeding the limit may terminate processes."
    ),
}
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
        # Resource Management
        # ------------------------------------------------------------

        self.resource_group = QGroupBox("Resource Management")
        self.resource_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )

        resource_outer = QVBoxLayout(self.resource_group)

        self.resource_container = QWidget()
        resource_layout = QVBoxLayout(self.resource_container)

        # Directive selection
        resource_row = QHBoxLayout()

        self.resource_combo = QComboBox()

        for key in RESOURCE_FIELDS:
            label = RESOURCE_LABELS[key]

            self.resource_combo.addItem(
                f"{label} ({key})",
                key,
            )

            index = self.resource_combo.count() - 1

            self.resource_combo.setItemData(
                index,
                RESOURCE_TOOLTIPS[key],
                Qt.ItemDataRole.ToolTipRole,
            )

        self.resource_combo.setToolTip(
            "Select the resource directive to configure."
        )

        self.resource_value = QLineEdit()
        self.resource_value.setPlaceholderText("Enter value")

        self.btn_resource_add = QPushButton("Add")

        resource_row.addWidget(self.resource_combo, 3)
        resource_row.addWidget(self.resource_value, 1)
        resource_row.addWidget(self.btn_resource_add)

        resource_layout.addLayout(resource_row)

        # Configured resources
        resource_layout.addWidget(
            QLabel("Configured Resources:")
        )

        self.resource_list = QListWidget()
        self.resource_list.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        self.resource_list.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        row_height = self.resource_list.fontMetrics().height() + 8

        self.resource_list.setFixedHeight(
            row_height * 3
            + self.resource_list.frameWidth() * 2
            + 4
        )
        resource_layout.addWidget(self.resource_list)

        # Edit / Remove
        action_row = QHBoxLayout()

        self.btn_resource_edit = QPushButton("Edit")
        self.btn_resource_remove = QPushButton("Remove")

        self.btn_resource_edit.setEnabled(False)
        self.btn_resource_remove.setEnabled(False)

        action_row.addWidget(self.btn_resource_edit)
        action_row.addWidget(self.btn_resource_remove)
        action_row.addStretch()

        resource_layout.addLayout(action_row)

        resource_outer.addWidget(self.resource_container)

        main.addWidget(self.resource_group)

        # Internal state
        self._resource_values: dict[str, str] = {}
        self._editing_resource: str | None = None

        # Signals
        self.btn_resource_add.clicked.connect(
            self._add_resource
        )

        self.btn_resource_edit.clicked.connect(
            self._edit_resource
        )

        self.btn_resource_remove.clicked.connect(
            self._remove_resource
        )

        self.resource_list.itemDoubleClicked.connect(
            lambda _: self._edit_resource()
        )

        self.resource_list.itemSelectionChanged.connect(
            self._update_resource_buttons
        )

        self.resource_combo.currentIndexChanged.connect(
            lambda _: self._update_resource_input()
        )

        self._update_resource_input()
        self._refresh_resource_list()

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

        self.type_combo.setToolTip(
            "Systemd service execution type."
        )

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

        self._resource_values.clear()
        self._editing_resource = None

        resources = {
            "Nice": service.nice,
            "CPUWeight": service.cpu_weight,
            "IOWeight": service.io_weight,
            "MemoryMax": service.memory_max,
        }

        for directive, value in resources.items():
            if value is not None:
                self._resource_values[directive] = str(value)

        self.resource_value.clear()
        self.btn_resource_add.setText("Add")

        self._refresh_resource_list()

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
        nice = (
            int(self._resource_values["Nice"])
            if "Nice" in self._resource_values
            else None
        )

        cpu_weight = (
            int(self._resource_values["CPUWeight"])
            if "CPUWeight" in self._resource_values
            else None
        )

        io_weight = (
            int(self._resource_values["IOWeight"])
            if "IOWeight" in self._resource_values
            else None
        )

        memory_max = self._resource_values.get("MemoryMax")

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
    def _resource_group_toggled(self, expanded: bool) -> None:
        for child in self.resource_group.findChildren(QWidget):
            if child is self.resource_group:
                continue
            child.setVisible(expanded)

        self.resource_group.updateGeometry()
    def _update_resource_input(self) -> None:
        """Configure the value editor for the selected directive."""

        directive = self.resource_combo.currentData()
        validator: QValidator
        
        match directive:
            case "Nice":
                validator = QIntValidator(-20, 19, self)
                placeholder = "-20 to 19"

            case "CPUWeight" | "IOWeight":
                validator = QIntValidator(1, 10000, self)
                placeholder = "1 to 10000"

            case "MemoryMax":
                validator = QRegularExpressionValidator(
                    QRegularExpression(r".*"),
                    self,
                )
                placeholder = "e.g. 512M, 1G, infinity"

            case _:
                validator = QRegularExpressionValidator(
                    QRegularExpression(r".*"),
                    self,
                )
                placeholder = "Enter value"

        self.resource_value.setValidator(validator)
        self.resource_value.setPlaceholderText(placeholder)
        self.resource_value.setToolTip(
            RESOURCE_TOOLTIPS.get(directive, "")
        )
    def _add_resource(self) -> None:
        """Add or update a resource directive."""

        directive = self.resource_combo.currentData()
        value = self.resource_value.text().strip()

        if not directive:
            return

        if not value:
            QMessageBox.warning(
                self,
                "Missing Resource Value",
                f"Enter a value for {directive}.",
            )
            return

        # Validate numeric directives.
        if directive in ("Nice", "CPUWeight", "IOWeight"):
            try:
                number = int(value)
            except ValueError:
                QMessageBox.warning(
                    self,
                    "Invalid Resource Value",
                    f"{directive} requires an integer.",
                )
                return

            minimum, maximum = (
                (-20, 19)
                if directive == "Nice"
                else (1, 10000)
            )

            if not minimum <= number <= maximum:
                QMessageBox.warning(
                    self,
                    "Invalid Resource Value",
                    (
                        f"{directive} must be between "
                        f"{minimum} and {maximum}."
                    ),
                )
                return

            value = str(number)

        elif directive == "MemoryMax":
            if value.lower() != "infinity":
                import re

                if not re.fullmatch(
                    r"\d+(?:\.\d+)?[KMGTPE]?",
                    value,
                    re.IGNORECASE,
                ):
                    QMessageBox.warning(
                        self,
                        "Invalid Memory Limit",
                        (
                            "MemoryMax must be a valid memory size.\n\n"
                            "Examples: 512M, 1G, infinity"
                        ),
                    )
                    return

        # Editing an existing directive.
        if self._editing_resource is not None:
            old_directive = self._editing_resource

            if (
                directive != old_directive
                and directive in self._resource_values
            ):
                QMessageBox.warning(
                    self,
                    "Duplicate Resource",
                    f"{directive} is already configured.",
                )
                return

            if directive != old_directive:
                self._resource_values.pop(old_directive, None)

        # Adding a new directive.
        elif directive in self._resource_values:
            QMessageBox.warning(
                self,
                "Duplicate Resource",
                (
                    f"{directive} is already configured.\n\n"
                    "Select it and use Edit to change its value."
                ),
            )
            return

        self._resource_values[directive] = value

        self._editing_resource = None
        self.btn_resource_add.setText("Add")
        self.resource_value.clear()

        self._refresh_resource_list()
    def _edit_resource(self) -> None:
        """Load the selected resource for editing."""

        item = self.resource_list.currentItem()

        if item is None:
            return

        directive = item.data(Qt.ItemDataRole.UserRole)

        if directive not in self._resource_values:
            return

        index = self.resource_combo.findData(directive)

        if index < 0:
            return

        self._editing_resource = directive

        self.resource_combo.setCurrentIndex(index)
        self.resource_value.setText(
            self._resource_values[directive]
        )

        self.btn_resource_add.setText("Update")
        self.resource_value.setFocus()
        self.resource_value.selectAll()
    def _remove_resource(self) -> None:
        """Remove the selected resource directive."""

        item = self.resource_list.currentItem()

        if item is None:
            return

        directive = item.data(Qt.ItemDataRole.UserRole)

        self._resource_values.pop(directive, None)

        if self._editing_resource == directive:
            self._editing_resource = None
            self.btn_resource_add.setText("Add")
            self.resource_value.clear()

        self._refresh_resource_list()
    def _update_resource_buttons(self) -> None:
        """Update resource action button states."""

        selected = self.resource_list.currentItem() is not None

        self.btn_resource_edit.setEnabled(selected)
        self.btn_resource_remove.setEnabled(selected)
    def _refresh_resource_list(self) -> None:
        """Refresh the configured resource display."""

        self.resource_list.clear()

        for directive in RESOURCE_FIELDS:
            if directive not in self._resource_values:
                continue

            value = self._resource_values[directive]

            item = QListWidgetItem(
                f"{RESOURCE_LABELS[directive]}: "
                f"{value} ({directive})"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                directive,
            )

            item.setToolTip(
                RESOURCE_TOOLTIPS.get(directive, "")
            )

            self.resource_list.addItem(item)

        self._update_resource_buttons()
    def _adjust_resource_list_height(self) -> None:
        adjust_list_widget_height(
            self.resource_list,
            minimum_rows=1,
            maximum_rows=4,
        )
    