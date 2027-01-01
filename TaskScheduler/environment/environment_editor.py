# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-11-22
 Modified: 2027-01-01
 File: TaskScheduler/ui/widgets/environment_editor.py
 Version: 1.0.0
 Description: Environment Variable Editor
"""
import re

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from .model import EnvironmentVariable


class EnvironmentVariableEditor(QDialog):
    def __init__(
        self,
        existing_variables=None,
        parent=None,
    ):
        super().__init__(parent)

        self.setWindowTitle("Add or Modify Environment Variable")
        self.setModal(True)
        self.resize(600, 220)

        self.variable = None
        self.original_name = ""
        self.existing_variables = existing_variables or []
        main = QVBoxLayout(self)

        #
        # Details
        #
        details_layout = QGridLayout()

        details_layout.addWidget(QLabel("Name:"), 0, 0)

        self.name_edit = QLineEdit()
        self.name_edit.setToolTip(
            "Environment variable name (MAILTO, PATH, HOME, etc.)"
        )
        details_layout.addWidget(self.name_edit, 0, 1)

        details_layout.addWidget(QLabel("Value:"), 1, 0)

        self.value_edit = QLineEdit()
        self.value_edit.setToolTip(
            "Environment variable value"
        )
        details_layout.addWidget(self.value_edit, 1, 1)

        details_layout.addWidget(QLabel("Comment:"), 2, 0)

        self.comment_edit = QLineEdit()
        self.comment_edit.setToolTip(
            "Optional description"
        )
        details_layout.addWidget(self.comment_edit, 2, 1)

        self.enable_box = QCheckBox("Enable Variable")
        self.enable_box.setChecked(True)

        details_layout.addWidget(
            self.enable_box,
            3,
            0,
            1,
            2,
        )

        main.addLayout(details_layout)

        #
        # Buttons
        #
        buttons = QHBoxLayout()
        buttons.addStretch()

        ok = QPushButton("OK")
        cancel = QPushButton("Cancel")

        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)

        buttons.addWidget(ok)
        buttons.addWidget(cancel)

        main.addLayout(buttons)

    def set_variable(self, variable: EnvironmentVariable):
        self.variable = variable

        self.original_name = variable.name

        self.name_edit.setText(variable.name)
        self.value_edit.setText(variable.value)
        self.comment_edit.setText(variable.comment)
        self.enable_box.setChecked(variable.enabled)
    
    def get_variable(self) -> EnvironmentVariable:
        """
        Return EnvironmentVariable from editor contents.
        """

        return EnvironmentVariable(
            name=self.name_edit.text().strip(),
            value=self.value_edit.text().strip(),
            comment=self.comment_edit.text().strip(),
            enabled=self.enable_box.isChecked(),
        )

    def validate_variable(self) -> bool:
        """
        Validate the environment variable before accepting.

        Checks name syntax and duplicate names.
        """

        name = self.name_edit.text().strip()

        # Name is required.
        if not name:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Variable name is required.",
            )
            self.name_edit.setFocus()
            return False

        # Validate environment variable naming rules.
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            QMessageBox.warning(
                self,
                "Validation Error",
                (
                    "Variable names must begin with a letter or underscore "
                    "and contain only letters, numbers, and underscores."
                ),
            )
            self.name_edit.setFocus()
            return False

        # Duplicate detection (case-sensitive).
        for variable in self.existing_variables:
            if (
                variable.name == name
                and variable.name != self.original_name
            ):
                QMessageBox.warning(
                    self,
                    "Validation Error",
                    f"Variable '{name}' already exists.",
                )
                self.name_edit.setFocus()
                return False

        return True

    def accept(self):
        if not self.validate_variable():
            return

        self.variable = self.get_variable()

        super().accept()