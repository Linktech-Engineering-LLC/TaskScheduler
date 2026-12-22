# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: TaskScheduler/systemd/timer_editor_panel.py
Description: Editor panel for systemd timer unit configuration.
"""
from collections.abc import Callable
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
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
)

from .builder import ScheduleBuilderDialog
from .models import (
    SystemdScheduleDescriptor,
    SystemdTimerUnit,
)

from PythonTools.gui import adjust_plain_text_height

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
MONOTONIC_LABELS = {
    "OnBootSec": "After system boot",
    "OnStartupSec": "After systemd starts",
    "OnActiveSec": "After timer activation",
    "OnUnitActiveSec": "After task last started",
    "OnUnitInactiveSec": "After task became inactive",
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
        
        self.timespan_validator: (
            Callable[[str], tuple[bool, str]] | None
        ) = None
        
        self.build_ui()

    def build_ui(self) -> None:
        main = QVBoxLayout(self)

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
        self.calendar_edit.textChanged.connect(
            self._adjust_calendar_height
        )
        self._adjust_calendar_height()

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

        monotonic_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )

        monotonic_layout = QVBoxLayout(monotonic_group)

        # Trigger selection
        trigger_row = QHBoxLayout()

        self.monotonic_combo = QComboBox()

        for key in MONOTONIC_FIELDS:
            label = MONOTONIC_LABELS[key]

            self.monotonic_combo.addItem(
                f"{label} ({key})",
                key,
            )

            index = self.monotonic_combo.count() - 1

            self.monotonic_combo.setItemData(
                index,
                MONOTONIC_TOOLTIPS[key],
                Qt.ItemDataRole.ToolTipRole,
            )

        self.monotonic_combo.setToolTip(
            "Select the event that starts the countdown."
        )

        self.monotonic_delay = QLineEdit()
        self.monotonic_delay.setPlaceholderText("e.g. 5min")
        self.monotonic_delay.setToolTip(
            "Enter the delay after the selected event."
        )

        self.btn_monotonic_add = QPushButton("Add")
        self.btn_monotonic_add.setToolTip(
            "Add or update the selected monotonic trigger."
        )

        trigger_row.addWidget(self.monotonic_combo, 3)
        trigger_row.addWidget(self.monotonic_delay, 1)
        trigger_row.addWidget(self.btn_monotonic_add)

        monotonic_layout.addLayout(trigger_row)

        # Configured triggers
        monotonic_layout.addWidget(
            QLabel("Configured Triggers:")
        )

        self.monotonic_list = QListWidget()

        self.monotonic_list.setToolTip(
            "Monotonic triggers currently configured for this timer."
        )

        self.monotonic_list.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        self.monotonic_list.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        monotonic_layout.addWidget(self.monotonic_list)

        # Edit / Remove buttons
        action_row = QHBoxLayout()

        self.btn_monotonic_edit = QPushButton("Edit")
        self.btn_monotonic_remove = QPushButton("Remove")
        self.btn_monotonic_edit.setEnabled(False)
        self.btn_monotonic_remove.setEnabled(False)

        action_row.addWidget(self.btn_monotonic_edit)
        action_row.addWidget(self.btn_monotonic_remove)
        action_row.addStretch()

        monotonic_layout.addLayout(action_row)

        main.addWidget(monotonic_group)

        # Internal state
        self._monotonic_values: dict[str, str] = {}
        self._editing_monotonic: str | None = None

        # Signals
        self.btn_monotonic_add.clicked.connect(
            self._add_monotonic_trigger
        )

        self.btn_monotonic_edit.clicked.connect(
            self._edit_monotonic_trigger
        )

        self.btn_monotonic_remove.clicked.connect(
            self._remove_monotonic_trigger
        )

        self.monotonic_list.itemDoubleClicked.connect(
            lambda _: self._edit_monotonic_trigger()
        )

        self.monotonic_list.itemSelectionChanged.connect(
            self._update_monotonic_buttons
        )
        self._refresh_monotonic_list()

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
        self.preview_group = QGroupBox("Upcoming Executions")
        preview_layout = QVBoxLayout(self.preview_group)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMinimumHeight(100)
        self.preview.setToolTip(
            "Displays upcoming scheduled times calculated by systemd. "
            "This information cannot be edited."
        )

        preview_layout.addWidget(self.preview)

        main.addWidget(self.preview_group)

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
        main.addStretch()

    def set_timer(
        self,
        timer: SystemdTimerUnit,
        schedule: SystemdScheduleDescriptor,
    ) -> None:
        """
        Populate the scheduling controls from an existing timer.
        """

        self._timer = timer
        self._schedule = schedule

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

        self._monotonic_values = dict(
            schedule.monotonic
        )

        self._editing_monotonic = None
        self.btn_monotonic_add.setText("Add")
        self.monotonic_delay.clear()

        self._refresh_monotonic_list()

    def get_timer(self) -> SystemdTimerUnit:
        """
        Return timer configuration from the editor.

        Identity fields are managed by SystemdJobEditor.
        """

        if self._timer is not None:
            return replace(
                self._timer,
                on_calendar=self.get_calendar(),
                persistent=self.persistent_box.isChecked(),
                accuracy_sec=self.accuracy_edit.text().strip() or None,
                randomized_delay_sec=self.delay_edit.text().strip() or None,
            )

        return SystemdTimerUnit(
            name="",
            fragment_path=Path(),
            description=None,
            unit=None,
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
        return dict(self._monotonic_values)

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
    def set_edit_mode(self, editing: bool) -> None:
        """
        Show runtime information only when editing an existing timer.
        """
        self.preview_group.setVisible(editing)        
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
    def _adjust_calendar_height(self) -> None:
        expressions = self.get_calendar()

        adjust_plain_text_height(
            self.calendar_edit,
            minimum_lines=2 if not expressions else 1,
            maximum_lines=8,
        )
    def _refresh_monotonic_list(self) -> None:
        self.monotonic_list.clear()

        for key in MONOTONIC_FIELDS:
            if key not in self._monotonic_values:
                continue

            value = self._monotonic_values[key]

            label = MONOTONIC_LABELS[key]

            item = QListWidgetItem(
                f"{label}: {value}  ({key})"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                key,
            )

            item.setToolTip(
                MONOTONIC_TOOLTIPS[key]
            )

            self.monotonic_list.addItem(item)

        # Compact list, maximum eight visible rows
        visible_rows = max(
            1,
            min(self.monotonic_list.count(), 8),
        )

        row_height = self.monotonic_list.sizeHintForRow(0)

        if row_height <= 0:
            row_height = self.monotonic_list.fontMetrics().height() + 8

        self.monotonic_list.setFixedHeight(
            visible_rows * row_height
            + self.monotonic_list.frameWidth() * 2
            + 4
        )
    def _add_monotonic_trigger(self) -> None:
        key = self.monotonic_combo.currentData()
        value = self.monotonic_delay.text().strip()

        if not value:
            QMessageBox.warning(
                self,
                "Missing Delay",
                "Enter a delay such as 5min or 1h.",
            )
            return
        '''
        if self.timespan_validator is None:
            QMessageBox.warning(
                self,
                "Validation Unavailable",
                "Systemd duration validation is not configured.",
            )
            return

        try:
            valid, message = self.timespan_validator(value)

        except Exception as exc:
            QMessageBox.warning(
                self,
                "Validation Error",
                str(exc),
            )
            return
        if not valid:
            QMessageBox.warning(
                self,
                "Invalid Monotonic Delay",
                message,
            )
            return
        '''
    
        if (
            key in self._monotonic_values
            and self._editing_monotonic != key
        ):
            QMessageBox.information(
                self,
                "Duplicate Trigger",
                (
                    f"{key} is already configured.\n\n"
                    "Select the existing trigger and choose Edit."
                ),
            )
            return

        if (
            self._editing_monotonic is not None
            and self._editing_monotonic != key
        ):
            del self._monotonic_values[
                self._editing_monotonic
            ]

        self._monotonic_values[key] = value

        self._editing_monotonic = None

        self.btn_monotonic_add.setText("Add")

        self.monotonic_delay.clear()

        self._refresh_monotonic_list()
    def _edit_monotonic_trigger(self) -> None:
        item = self.monotonic_list.currentItem()

        if item is None:
            return

        key = item.data(
            Qt.ItemDataRole.UserRole
        )

        index = self.monotonic_combo.findData(key)

        if index >= 0:
            self.monotonic_combo.setCurrentIndex(index)

        self.monotonic_delay.setText(
            self._monotonic_values[key]
        )

        self._editing_monotonic = key

        self.btn_monotonic_add.setText("Update")

        self.monotonic_delay.setFocus()
    def _remove_monotonic_trigger(self) -> None:
        item = self.monotonic_list.currentItem()

        if item is None:
            return

        key = item.data(
            Qt.ItemDataRole.UserRole
        )

        self._monotonic_values.pop(key, None)

        if self._editing_monotonic == key:
            self._editing_monotonic = None
            self.btn_monotonic_add.setText("Add")
            self.monotonic_delay.clear()

        self._refresh_monotonic_list()
    def _update_monotonic_buttons(self) -> None:
        selected = (
            self.monotonic_list.currentItem() is not None
        )

        self.btn_monotonic_edit.setEnabled(selected)
        self.btn_monotonic_remove.setEnabled(selected)
                    