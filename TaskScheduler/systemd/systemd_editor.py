# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-20
 Modified: 2026-12-20
 File: TaskScheduler/systemd/systemd_editor.py
 Version: 1.0.0
 Description: Description of this module
"""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class AdvancedScheduleWidget(QWidget):

    validationRequested = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)

        # Calendar expressions
        layout.addWidget(
            QLabel("OnCalendar expressions (one per line):")
        )
        self.calendar_edit = QPlainTextEdit()
        self.calendar_edit.setPlaceholderText(
            "daily\n"
            "Mon..Fri *-*-* 08:00:00"
        )

        layout.addWidget(self.calendar_edit)

        # Timer options
        options = QFormLayout()

        self.persistent_box = QCheckBox(
            "Execute missed calendar events"
        )

        self.accuracy_edit = QLineEdit()
        self.accuracy_edit.setPlaceholderText("1min")

        self.delay_edit = QLineEdit()
        self.delay_edit.setPlaceholderText("0")

        options.addRow(
            "Persistent:",
            self.persistent_box,
        )

        options.addRow(
            "AccuracySec:",
            self.accuracy_edit,
        )

        options.addRow(
            "RandomizedDelaySec:",
            self.delay_edit,
        )

        layout.addLayout(options)

        # Validation
        buttons = QHBoxLayout()

        self.btn_validate = QPushButton(
            "Validate Schedule"
        )

        buttons.addWidget(self.btn_validate)
        buttons.addStretch()

        layout.addLayout(buttons)

        # Preview
        layout.addWidget(
            QLabel("Upcoming Executions:")
        )

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)

        layout.addWidget(self.preview)

    def get_calendar(self) -> list[str]:
        return [
            line.strip()
            for line in self.calendar_edit.toPlainText().splitlines()
            if line.strip()
        ]

    def set_calendar(
        self,
        expressions: list[str],
    ) -> None:

        self.calendar_edit.setPlainText(
            "\n".join(expressions)
        )

    def get_timer_options(self) -> dict:
        return {
            "persistent": self.persistent_box.isChecked(),
            "accuracy_sec": (
                self.accuracy_edit.text().strip() or None
            ),
            "randomized_delay_sec": (
                self.delay_edit.text().strip() or None
            ),
        }
    def request_validation(self):
        expressions = self.get_calendar()

        if not expressions:
            self.preview.setPlainText(
                "No calendar expressions specified."
            )
            return

        self.preview.setPlainText(
            "Validating schedule..."
        )

        self.validationRequested.emit(expressions)

    def show_validation_result(
        self,
        success: bool,
        message: str,
    ) -> None:
        self.preview.setPlainText(message)
        

class SystemdJobEditor(QDialog):

    validationRequested = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)

        # Existing initialization...
        self.advanced_schedule = AdvancedScheduleWidget(self)

        self.advanced_schedule.validationRequested.connect(
            self.validationRequested.emit
        )

    def show_validation_result(
        self,
        success: bool,
        message: str,
    ) -> None:
        self.advanced_schedule.show_validation_result(
            success,
            message,
        )