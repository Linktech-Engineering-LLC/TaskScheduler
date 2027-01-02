# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/gui/service_parameter_editor.py
Description: Reusable editor for systemd service parameters.
"""

from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import QRegularExpression, Qt
from PySide6.QtGui import QIntValidator, QRegularExpressionValidator
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

ParameterValue = str | list[str]
RESOURCE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "Nice": {
        "label": "Process priority",
        "tooltip": (
            "Process scheduling priority.\n"
            "Range: -20 to 19."
        ),
        "type": "integer",
        "minimum": -20,
        "maximum": 19,
    },
    "CPUWeight": {
        "label": "CPU allocation weight",
        "tooltip": "Relative CPU allocation weight.",
        "type": "integer",
        "minimum": 1,
        "maximum": 10000,
    },
    "IOWeight": {
        "label": "I/O allocation weight",
        "tooltip": "Relative I/O allocation weight.",
        "type": "integer",
        "minimum": 1,
        "maximum": 10000,
    },
    "MemoryMax": {
        "label": "Memory limit",
        "tooltip": "Examples: 512M, 1G, infinity.",
        "type": "memory",
    },
}
SERVICE_OPTION_DEFINITIONS: dict[str, dict[str, Any]] = {
    "Restart": {
        "label": "Restart policy",
        "tooltip": "Controls automatic service restarts.",
        "type": "choice",
        "choices": [
            "no",
            "on-success",
            "on-failure",
            "on-abnormal",
            "on-watchdog",
            "on-abort",
            "always",
        ],
    },
    "RestartSec": {
        "label": "Restart delay",
        "tooltip": "Delay before restarting a service.",
        "type": "timespan",
        "placeholder": "e.g. 5s",
    },
    "TimeoutStartSec": {
        "label": "Startup timeout",
        "tooltip": "Maximum time allowed for service startup.",
        "type": "timespan",
        "placeholder": "e.g. 15min",
    },
    "RuntimeMaxSec": {
        "label": "Runtime limit",
        "tooltip": "Maximum service runtime.",
        "type": "timespan",
        "placeholder": "e.g. 1h",
    },
    "StandardOutput": {
        "label": "Standard output",
        "tooltip": "Destination for standard output.",
        "type": "choice",
        "choices": [
            "journal",
            "null",
            "inherit",
            "kmsg",
            "journal+console",
        ],
    },
    "StandardError": {
        "label": "Standard error",
        "tooltip": "Destination for standard error.",
        "type": "choice",
        "choices": [
            "inherit",
            "journal",
            "null",
            "kmsg",
            "journal+console",
        ],
    },
    "ExecStartPre": {
        "label": "Pre-start commands",
        "tooltip": (
            "Commands executed before ExecStart.\n"
            "Enter one command per line."
        ),
        "type": "commands",
    },
    "ExecStartPost": {
        "label": "Post-start commands",
        "tooltip": (
            "Commands executed after ExecStart startup completes.\n"
            "Enter one command per line."
        ),
        "type": "commands",
    },
}
UNIT_DEFINITIONS: dict[str, dict[str, Any]] = {
    "Documentation": {
        "label": "Documentation",
        "tooltip": "Documentation references for this unit.",
        "type": "value_list",
    },
    "Requires": {
        "label": "Required units",
        "tooltip": "Units required for this service.",
        "type": "value_list",
    },
    "Wants": {
        "label": "Wanted units",
        "tooltip": "Units started when this service starts.",
        "type": "value_list",
    },
    "After": {
        "label": "Start after",
        "tooltip": "Units that must be ordered before this service.",
        "type": "value_list",
    },
    "Before": {
        "label": "Start before",
        "tooltip": "Units that must be ordered after this service.",
        "type": "value_list",
    },
    "Conflicts": {
        "label": "Conflicting units",
        "tooltip": "Units that cannot remain active alongside this service.",
        "type": "value_list",
    },
}
class ServiceParameterEditor(QWidget):
    """
    Reusable editor for a defined set of service parameters.

    Responsibilities:
        - Display available directives
        - Validate parameter values
        - Add, edit, and remove configured directives
        - Return configured values

    Does not modify systemd units or service models.
    """

    def __init__(
        self,
        definitions: dict[str, dict[str, Any]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.definitions = definitions

        self._values: dict[str, ParameterValue] = {}
        self._editing: str | None = None

        self._build_ui()

    # ------------------------------------------------------------
    # UI
    # ------------------------------------------------------------

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(6)

        # Directive selection
        selection_row = QHBoxLayout()

        self.directive_combo = QComboBox()

        for directive, definition in self.definitions.items():
            label = definition.get("label", directive)

            self.directive_combo.addItem(
                f"{label} ({directive})",
                directive,
            )

            index = self.directive_combo.count() - 1

            self.directive_combo.setItemData(
                index,
                definition.get("tooltip", ""),
                Qt.ItemDataRole.ToolTipRole,
            )

        # Value editors
        self.value_stack = QStackedWidget()
        self.value_stack.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.value_edit = QLineEdit()
        self.value_edit.setPlaceholderText("Enter value")

        self.value_combo = QComboBox()
        self.btn_commands = QPushButton("Edit Commands...")
        self.value_stack.addWidget(self.value_edit)
        self.value_stack.addWidget(self.value_combo)
        self.value_stack.addWidget(self.btn_commands)

        self.btn_add = QPushButton("Add")

        selection_row.addWidget(self.directive_combo, 3)
        selection_row.addWidget(self.value_stack, 1)
        selection_row.addWidget(self.btn_add)

        layout.addLayout(selection_row)
        layout.addStretch()
        # Configured directives
        layout.addWidget(QLabel("Configured Parameters:"))

        self.parameter_list = QListWidget()
        self.parameter_list.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        row_height = (
            self.parameter_list.fontMetrics().height() + 8
        )

        self.parameter_list.setMinimumHeight(
            row_height * 3
            + self.parameter_list.frameWidth() * 2
            + 4
        )

        self.parameter_list.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        layout.addWidget(self.parameter_list)

        # Edit / Remove
        action_row = QHBoxLayout()

        self.btn_edit = QPushButton("Edit")
        self.btn_remove = QPushButton("Remove")

        self.btn_edit.setEnabled(False)
        self.btn_remove.setEnabled(False)

        action_row.addWidget(self.btn_edit)
        action_row.addWidget(self.btn_remove)
        action_row.addStretch()

        layout.addLayout(action_row)

        # Signals
        self.directive_combo.currentIndexChanged.connect(
            self._update_value_editor
        )

        self.btn_add.clicked.connect(self._add_parameter)
        self.btn_edit.clicked.connect(self._edit_parameter)
        self.btn_remove.clicked.connect(self._remove_parameter)

        self.parameter_list.itemDoubleClicked.connect(
            lambda _: self._edit_parameter()
        )

        self.parameter_list.itemSelectionChanged.connect(
            self._update_buttons
        )
        self.btn_commands.clicked.connect(
            self._add_parameter
        )

        self._update_value_editor()
        self._refresh_list()

    # ------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------

    def set_values(
        self,
        values: dict[str, ParameterValue],
    ) -> None:
        """
        Replace configured parameter values.

        Copy list values to prevent external mutation.
        """

        unknown = set(values) - set(self.definitions)

        if unknown:
            raise ValueError(
                f"Unsupported service parameters: {sorted(unknown)}"
            )

        self._values = {
            key: value.copy() if isinstance(value, list) else value
            for key, value in values.items()
        }

        self._editing = None
        self.btn_add.setText("Add")
        self.value_edit.clear()
        self.value_combo.setCurrentIndex(0)

        self._refresh_list()

    def get_values(self) -> dict[str, ParameterValue]:
        """
        Return a copy of configured parameter values.
        """

        return {
            key: value.copy() if isinstance(value, list) else value
            for key, value in self._values.items()
        }

    def get_scalar(self, directive: str) -> str | None:
        """
        Return a single-value parameter.

        Raise an error if the parameter contains a command list.
        """
        value = self._values.get(directive)

        if value is None:
            return None

        if not isinstance(value, str):
            raise TypeError(
                f"{directive} contains multiple values."
            )

        return value

    def get_commands(self, directive: str) -> list[str]:
        """
        Return an independent copy of a command list.
        """
        value = self._values.get(directive)

        if value is None:
            return []

        if not isinstance(value, list):
            raise TypeError(
                f"{directive} is not a command list."
            )

        return value.copy()

    # ------------------------------------------------------------
    # Value editor
    # ------------------------------------------------------------
    def _add_unit_value(
        self,
        directive: str,
        value: str,
    ) -> None:
        """
        Add a Units directive value.

        Multiple values per directive are allowed.
        Duplicate values within the same directive are rejected.
        """

        value = value.strip()

        if not value:
            QMessageBox.warning(
                self,
                "Invalid Value",
                "A value is required.",
            )
            return

        existing = self._values.get(directive, [])

        if isinstance(existing, str):
            existing = [existing]

        if value in existing:
            QMessageBox.warning(
                self,
                "Duplicate Value",
                f"{directive} already contains '{value}'.",
            )
            return

        self._values[directive] = [*existing, value]

        self.value_edit.clear()
        self._refresh_list()

    def _update_value_editor(self) -> None:
        directive = self.directive_combo.currentData()

        if directive is None:
            return

        definition = self.definitions[directive]
        value_type = definition.get("type", "string")

        self.value_edit.clear()
        self.value_edit.setValidator(
            QRegularExpressionValidator(
                QRegularExpression(r".*"),
                self.value_edit,
            )
        )
        self.value_combo.clear()

        tooltip = definition.get("tooltip", "")

        if value_type == "commands":
            self.value_stack.setCurrentWidget(
                self.btn_commands
            )

            self.btn_commands.setToolTip(
                "Open the command-list editor."
            )

        elif value_type == "choice":
            self.value_combo.addItems(
                definition.get("choices", [])
            )
            self.value_stack.setFixedHeight(28)
            self.value_stack.setCurrentWidget(
                self.value_combo
            )

            self.value_combo.setToolTip(tooltip)

        else:
            self.value_stack.setCurrentWidget(
                self.value_edit
            )
            self.value_stack.setFixedHeight(28)
            self.value_edit.setToolTip(tooltip)

            if value_type == "integer":
                minimum = definition.get(
                    "minimum",
                    -2147483648,
                )
                maximum = definition.get(
                    "maximum",
                    2147483647,
                )

                self.value_edit.setValidator(
                    QIntValidator(
                        minimum,
                        maximum,
                        self,
                    )
                )

                self.value_edit.setPlaceholderText(
                    f"{minimum} to {maximum}"
                )

            else:
                self.value_edit.setPlaceholderText(
                    definition.get(
                        "placeholder",
                        "Enter value",
                    )
                )

    def _current_value(self) -> str:
        """Return the value from the active scalar editor."""

        if self.value_stack.currentWidget() is self.value_combo:
            return self.value_combo.currentText().strip()

        return self.value_edit.text().strip()
    # ------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------

    def _validate_value(
        self,
        directive: str,
        value: ParameterValue,
    ) -> ParameterValue:
        definition = self.definitions[directive]
        value_type = definition.get("type", "string")

        if value_type == "commands":
            if not isinstance(value, list):
                raise ValueError(
                    f"{directive} requires a command list."
                )

            if not value:
                raise ValueError(
                    f"{directive} requires at least one command."
                )

            return value.copy()

        if not isinstance(value, str):
            raise ValueError( # noqa: TRY004
                f"{directive} requires a single value."
            )

        if not value:
            raise ValueError(
                f"{directive} requires a value."
            )

        if value_type == "integer":
            try:
                number = int(value)
            except ValueError:
                raise ValueError(
                    f"{directive} requires an integer."
                ) from None

            minimum = definition.get(
                "minimum",
                -2147483648,
            )
            maximum = definition.get(
                "maximum",
                2147483647,
            )

            if not minimum <= number <= maximum:
                raise ValueError(
                    f"{directive} must be between "
                    f"{minimum} and {maximum}."
                )

            return str(number)

        match value_type:
            case "memory":
                if (
                    value.lower() != "infinity"
                    and not re.fullmatch(
                        r"\d+(?:\.\d+)?[KMGTPE]?",
                        value,
                        re.IGNORECASE,
                    )
                ):
                    raise ValueError(
                        f"Invalid memory size for {directive}.\n"
                        "Examples: 512M, 1G, infinity"
                    )

            case "choice":
                choices = definition.get("choices", [])

                if value not in choices:
                    raise ValueError(
                        f"Invalid value for {directive}: {value}"
                    )

            case "timespan":
                if not re.fullmatch(
                    r"\d+(?:\.\d+)?"
                    r"(?:us|ms|s|sec|min|h|d|w)?",
                    value,
                    re.IGNORECASE,
                ):
                    raise ValueError(
                        f"Invalid time span for {directive}.\n"
                        "Examples: 30s, 5min, 1h"
                    )

        return value

    # ------------------------------------------------------------
    # Add / Update
    # ------------------------------------------------------------

    def _add_parameter(self) -> None:
        directive = self.directive_combo.currentData()

        if directive is None:
            return
        definition = self.definitions[directive]
        if definition.get("type") == "value_list":
            self._add_unit_value(
                directive,
                self.value_edit.text(),
            )
            return

        if definition.get("type") == "commands":
            existing = self._values.get(directive, [])

            if isinstance(existing, str):
                existing = []

            commands = self._edit_commands_dialog(
                directive,
                existing,
            )

            if commands is None:
                return

            value: ParameterValue = commands

        else:
            value = self._current_value()

        try:
            value = self._validate_value(
                directive,
                value,
            )
        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Invalid Parameter Value",
                str(exc),
            )
            return

        if self._editing is not None:
            old_directive = self._editing

            if (
                directive != old_directive
                and directive in self._values
            ):
                QMessageBox.warning(
                    self,
                    "Duplicate Parameter",
                    f"{directive} is already configured.",
                )
                return

            if directive != old_directive:
                self._values.pop(
                    old_directive,
                    None,
                )

        elif directive in self._values:
            QMessageBox.warning(
                self,
                "Duplicate Parameter",
                (
                    f"{directive} is already configured.\n\n"
                    "Select it and use Edit to modify its value."
                ),
            )
            return

        self._values[directive] = value

        self._editing = None
        self.btn_add.setText("Add")

        self.value_edit.clear()

        self._refresh_list()

    # ------------------------------------------------------------
    # Edit
    # ------------------------------------------------------------
    def _edit_commands_dialog(
        self,
        directive: str,
        commands: list[str],
    ) -> list[str] | None:
        """
        Edit an ordered list of commands.

        Return None when canceled.
        """

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Edit {directive} Commands")
        dialog.resize(750, 400)

        layout = QVBoxLayout(dialog)

        editor = QPlainTextEdit()
        editor.setPlaceholderText(
            "Enter one command per line"
        )
        editor.setPlainText("\n".join(commands))

        layout.addWidget(editor)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        layout.addWidget(buttons)

        def accept_commands() -> None:
            values = [
                line.strip()
                for line in editor.toPlainText().splitlines()
                if line.strip()
            ]

            if not values:
                QMessageBox.warning(
                    dialog,
                    "Missing Commands",
                    (
                        "At least one command is required.\n\n"
                        "To remove all commands, cancel this dialog "
                        "and use Remove in the Service Options panel."
                    ),
                )
                return

            dialog.accept()

        buttons.accepted.connect(accept_commands)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None

        return [
            line.strip()
            for line in editor.toPlainText().splitlines()
            if line.strip()
        ]

    def _edit_parameter(self) -> None:
        item = self.parameter_list.currentItem()

        if item is None:
            return

        directive = item.data(
            Qt.ItemDataRole.UserRole
        )

        if directive not in self._values:
            return

        index = self.directive_combo.findData(
            directive
        )

        if index < 0:
            return

        self._editing = directive

        self.directive_combo.setCurrentIndex(index)

        value = self._values[directive]

        if isinstance(value, list):
            commands = self._edit_commands_dialog(
                directive,
                value,
            )

            if commands is None:
                return

            self._values[directive] = commands
            self._editing = None
            self.btn_add.setText("Add")
            self._refresh_list()
            return

        elif isinstance(value, str):
            if self.value_stack.currentWidget() is self.value_combo:
                self.value_combo.setCurrentText(value)
            else:
                self.value_edit.setText(value)
                self.value_edit.setFocus()
                self.value_edit.selectAll()

        self.btn_add.setText("Update")

    # ------------------------------------------------------------
    # Remove
    # ------------------------------------------------------------

    def _remove_parameter(self) -> None:
        item = self.parameter_list.currentItem()

        if item is None:
            return

        directive = item.data(
            Qt.ItemDataRole.UserRole
        )

        self._values.pop(directive, None)

        if self._editing == directive:
            self._editing = None
            self.btn_add.setText("Add")
            self.value_edit.clear()

        self._refresh_list()

    # ------------------------------------------------------------
    # Display
    # ------------------------------------------------------------

    def _refresh_list(self) -> None:
        """Refresh the configured parameter display."""

        self.parameter_list.clear()

        for directive, definition in self.definitions.items():
            if directive not in self._values:
                continue

            value = self._values[directive]

            label = definition.get("label", directive)

            if isinstance(value, list):
                display_value = f"{len(value)} commands"
            else:
                display_value = value

            item = QListWidgetItem(
                f"{label}: {display_value} ({directive})"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                directive,
            )

            item.setToolTip(
                definition.get("tooltip", "")
            )

            self.parameter_list.addItem(item)

        self._update_buttons()

    def _update_buttons(self) -> None:
        selected = (
            self.parameter_list.currentItem()
            is not None
        )

        self.btn_edit.setEnabled(selected)
        self.btn_remove.setEnabled(selected)