# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/timer_editor_panel.py
Description: Editor panel for systemd timer unit configuration.
"""

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .builder import ScheduleBuilderDialog
from .models import (
    SystemdScheduleDescriptor,
    SystemdTimerUnit,
)

MONOTONIC_FIELDS = (
    "OnBootSec",
    "OnStartupSec",
    "OnActiveSec",
    "OnUnitActiveSec",
    "OnUnitInactiveSec",
)
MONOTONIC_TOOLTIPS = {
    "OnBootSec": (
        "Run after the specified time has elapsed since system boot.\n"
        "Example: 5min runs five minutes after boot."
    ),
    "OnStartupSec": (
        "Run after the specified time has elapsed since the systemd "
        "manager started.\n"
        "Example: 10min."
    ),
    "OnActiveSec": (
        "Run after the specified time has elapsed since this timer "
        "was activated.\n"
        "Example: 30min."
    ),
    "OnUnitActiveSec": (
        "Run after the specified time has elapsed since the associated "
        "service was last activated.\n"
        "Example: 1h."
    ),
    "OnUnitInactiveSec": (
        "Run after the specified time has elapsed since the associated "
        "service last became inactive.\n"
        "Example: 15min."
    ),
}
CALENDAR_PRESETS = (
    ("Custom Selection", None, "Leave existing calendar expressions unchanged."),
    ("Minutely", "minutely", "Run every minute."),
    ("Hourly", "hourly", "Run every hour at minute 00."),
    ("Daily", "daily", "Run every day at midnight."),
    ("Weekly", "weekly", "Run every Monday at midnight."),
    ("Monthly", "monthly", "Run on the first day of every month at midnight."),
    ("Quarterly", "quarterly", "Run on January 1, April 1, July 1, and October 1 at midnight."),
    ("Semiannually", "semiannually", "Run on January 1 and July 1 at midnight."),
    ("Yearly", "yearly", "Run on January 1 at midnight."),
)
class TimerEditorPanel(QWidget):

    validationRequested = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)

        self._timer: SystemdTimerUnit | None = None
        self._schedule: SystemdScheduleDescriptor | None = None

        self.monotonic_edits: dict[str, QLineEdit] = {}

        self.build_ui()

    def build_ui(self) -> None:
        main = QVBoxLayout(self)

        # ------------------------------------------------------------
        # Timer Unit
        # ------------------------------------------------------------
        unit_group = QGroupBox("Timer Unit")
        unit_layout = QFormLayout(unit_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("example.timer")
        self.name_edit.setToolTip("Name of the timer configuration. Usually ends in .timer.")

        self.description_edit = QLineEdit()
        self.description_edit.setToolTip("A short explanation of what this scheduled task does.")

        self.service_edit = QLineEdit()
        self.service_edit.setPlaceholderText("example.service")
        self.service_edit.setToolTip("The .service unit activated when the timer expires.")

        unit_layout.addRow("Name:", self.name_edit)
        unit_layout.addRow("Description:", self.description_edit)
        unit_layout.addRow("Service:", self.service_edit)

        main.addWidget(unit_group)

        # ------------------------------------------------------------
        # Calendar Scheduling
        # ------------------------------------------------------------
        calendar_group = QGroupBox("Calendar Scheduling")
        calendar_layout = QVBoxLayout(calendar_group)
        preset_row = QHBoxLayout()

        preset_row.addWidget(QLabel("Calendar Preset:"))

        self.calendar_preset = QComboBox()
        self.calendar_preset.setToolTip("Select a predefined schedule. The selected expression is added to the calendar list.")
        for index, (name, expression, tooltip) in enumerate(CALENDAR_PRESETS):
            self.calendar_preset.addItem(name, expression)

            self.calendar_preset.setItemData(
                index,
                tooltip,
                Qt.ItemDataRole.ToolTipRole,
            )

        self.calendar_preset.setToolTip(
            "Select a predefined systemd calendar schedule."
        )

        preset_row.addWidget(self.calendar_preset, 1)

        calendar_layout.addLayout(preset_row)

        calendar_layout.addWidget(
            QLabel("OnCalendar expressions (one per line):")
        )

        self.calendar_edit = QPlainTextEdit()
        self.calendar_edit.setPlaceholderText(
            "daily\n"
            "Mon..Fri *-*-* 08:00:00"
        )
        self.calendar_edit.setMinimumHeight(100)
        self.calendar_edit.setToolTip("Enter when the task should run. Use one calendar expression per line.")
        calendar_layout.addWidget(self.calendar_edit)

        builder_row = QHBoxLayout()

        self.btn_builder = QPushButton("Schedule Builder...")
        self.btn_builder.setToolTip("Open a visual editor to select months, days, weekdays, hours, and minutes.")
        self.btn_validate = QPushButton("Validate Schedule")
        self.btn_validate.setToolTip("Check calendar expressions and preview upcoming scheduled times.")

        builder_row.addWidget(self.btn_builder)
        builder_row.addWidget(self.btn_validate)
        builder_row.addStretch()

        calendar_layout.addLayout(builder_row)

        main.addWidget(calendar_group)

        # ------------------------------------------------------------
        # Monotonic Scheduling
        # ------------------------------------------------------------
        monotonic_group = QGroupBox("Monotonic Scheduling")
        monotonic_layout = QFormLayout(monotonic_group)

        for key in MONOTONIC_FIELDS:
            edit = QLineEdit()
            edit.setPlaceholderText("e.g. 5min, 1h, 24h")
            edit.setToolTip(MONOTONIC_TOOLTIPS[key])
            self.monotonic_edits[key] = edit
            monotonic_layout.addRow(f"{key}:", edit)

        main.addWidget(monotonic_group)

        # ------------------------------------------------------------
        # Timer Options
        # ------------------------------------------------------------
        options_group = QGroupBox("Timer Options")
        options_layout = QFormLayout(options_group)

        self.persistent_box = QCheckBox(
            "Execute missed calendar events"
        )
        self.persistent_box.setToolTip("Catch up on missed calendar events when the timer becomes active again.")
        self.accuracy_edit = QLineEdit()
        self.accuracy_edit.setPlaceholderText("1min")
        self.accuracy_edit.setToolTip("Allowed scheduling accuracy.")

        self.delay_edit = QLineEdit()
        self.delay_edit.setPlaceholderText("0")
        self.delay_edit.setToolTip("Add a randomized delay to scheduled activations.")

        options_layout.addRow(
            "Persistent:",
            self.persistent_box,
        )
        options_layout.addRow(
            "AccuracySec:",
            self.accuracy_edit,
        )
        options_layout.addRow(
            "RandomizedDelaySec:",
            self.delay_edit,
        )

        main.addWidget(options_group)

        # ------------------------------------------------------------
        # Validation Preview
        # ------------------------------------------------------------
        preview_group = QGroupBox("Upcoming Executions")
        preview_layout = QVBoxLayout(preview_group)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMinimumHeight(100)
        self.preview.setToolTip(
            "Displays upcoming scheduled times calculated by systemd. "
            "This information cannot be edited."
        )

        preview_layout.addWidget(self.preview)

        main.addWidget(preview_group)

        main.addStretch()

        # Signals
        self.btn_builder.clicked.connect(
            self.open_schedule_builder
        )
        self.calendar_preset.currentIndexChanged.connect(
            self._calendar_preset_changed
        )
        self.btn_validate.clicked.connect(
            self.request_validation
        )

    def set_timer(
        self,
        timer: SystemdTimerUnit,
        schedule: SystemdScheduleDescriptor,
    ) -> None:
        """
        Populate the panel from existing timer configuration.
        """

        self._timer = timer
        self._schedule = schedule

        self.name_edit.setText(timer.name)
        self.description_edit.setText(
            timer.description or ""
        )
        self.service_edit.setText(timer.unit or "")

        self.calendar_edit.setPlainText(
            "\n".join(timer.on_calendar)
        )

        self.persistent_box.setChecked(
            timer.persistent
        )

        self.accuracy_edit.setText(
            timer.accuracy_sec or ""
        )

        self.delay_edit.setText(
            timer.randomized_delay_sec or ""
        )

        for key, edit in self.monotonic_edits.items():
            edit.setText(
                schedule.monotonic.get(key, "")
            )

    def get_timer(self) -> SystemdTimerUnit:
        """
        Return timer configuration from the editor.
        """

        if self._timer is not None:
            return replace(
                self._timer,
                name=self.name_edit.text().strip(),
                description=self.description_edit.text().strip() or None,
                unit=self.service_edit.text().strip() or None,
                on_calendar=self.get_calendar(),
                persistent=self.persistent_box.isChecked(),
                accuracy_sec=self.accuracy_edit.text().strip() or None,
                randomized_delay_sec=self.delay_edit.text().strip() or None,
            )

        return SystemdTimerUnit(
            name=self.name_edit.text().strip(),
            fragment_path=Path(),
            description=self.description_edit.text().strip() or None,
            unit=self.service_edit.text().strip() or None,
            on_calendar=self.get_calendar(),
            persistent=self.persistent_box.isChecked(),
            accuracy_sec=self.accuracy_edit.text().strip() or None,
            randomized_delay_sec=self.delay_edit.text().strip() or None,
        )

    def get_calendar(self) -> list[str]:
        return [
            line.strip()
            for line in self.calendar_edit.toPlainText().splitlines()
            if line.strip()
        ]

    def get_monotonic(self) -> dict[str, str]:
        return {
            key: edit.text().strip()
            for key, edit in self.monotonic_edits.items()
            if edit.text().strip()
        }

    def request_validation(self) -> None:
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

    def open_schedule_builder(self) -> None:
        """
        Open the shared schedule-selection dialog.

        Conversion is deliberately delegated to the existing
        scheduler conversion logic.
        """

        dlg = ScheduleBuilderDialog(self)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        selection = dlg.get_schedule()

        QMessageBox.information(
            self,
            "Schedule Builder",
            (
                "Schedule selection captured.\n\n"
                "Conversion to OnCalendar must be performed "
                "by the scheduler conversion layer."
            ),
        )
    def _calendar_preset_changed(self, index: int) -> None:

        expression = self.calendar_preset.itemData(index)

        if expression is None:
            return

        try:
            expressions = self.get_calendar()

            if expression in expressions:
                QMessageBox.information(
                    self,
                    "Duplicate Calendar Expression",
                    f"'{expression}' is already in the schedule.",
                )
                return

            expressions.append(expression)

            self.calendar_edit.setPlainText(
                "\n".join(expressions)
            )

        finally:
            self.calendar_preset.blockSignals(True)
            self.calendar_preset.setCurrentIndex(0)
            self.calendar_preset.blockSignals(False)
        