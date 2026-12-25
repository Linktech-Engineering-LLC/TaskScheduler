# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-21
 Modified: 2026-12-25
 File: TaskScheduler/ui/widgets/schedule_editor.py
 Version: 1.0.0
 Description: Description of this module
"""


from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QGroupBox, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ...models import (
    DAYS,
    HOURS,
    MINUTES,
    MONTHS,
    PRESETS,
    WEEKDAYS,
    CronField,
    ScheduleSelection,
)


class CronButtonGroup(QGroupBox):

    def __init__(
        self,
        title: str = "",
        parent=None,
    ):
        super().__init__(title, parent)

        self.buttons: list[QPushButton] = []
class MinuteGroup(QGroupBox):

    def __init__(
        self,
        title: str = "Minutes",
        parent=None,
    ):
        super().__init__(title, parent)

        self.minute_grid: CronButtonGroup
        self.minute_preset: QComboBox


class ScheduleEditorWidget(QWidget):

    schedule_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._calendar_enabled = True
        self._date_enabled = True
        self._loading_schedule = False
        # ------------------------------------------------------------
        # Schedule Layout
        # ------------------------------------------------------------
        main = QVBoxLayout(self)
        middle = QGridLayout()

        # Left Column
        self.months_group: CronButtonGroup = self._make_months_group()
        self.days_group: CronButtonGroup = self._make_days_group()
        self.weekdays_group: CronButtonGroup = self._make_weekdays_group()

        middle.addWidget(self.months_group, 0, 0)
        middle.addWidget(self.days_group, 1, 0)
        middle.addWidget(self.weekdays_group, 2, 0)

        # ------------------------------------------------------------
        # Right Column - Time
        # ------------------------------------------------------------
        time_group = QGroupBox("Time")
        time_layout = QVBoxLayout(time_group)

        self.hours_group: CronButtonGroup = self._make_hours_group()
        self.minutes_group: MinuteGroup = self._make_minutes_group()

        time_layout.addWidget(self.hours_group)
        time_layout.addWidget(self.minutes_group)

        middle.addWidget(time_group, 0, 1, 3, 1)  # row, column  # rowspan, colspan

        # Give more room to Time
        middle.setColumnStretch(0, 2)
        middle.setColumnStretch(1, 3)

        main.addLayout(middle)

        # Initialize scheduling controls
        # Months, days, weekdays, hours, minutes
    def _make_grid_group(
        self,
        field: CronField,
        show_title: bool = True,
    ) -> CronButtonGroup:

        group = (
            CronButtonGroup(field.name)
            if show_title
            else CronButtonGroup()
        )

        layout = QGridLayout(group)

        buttons: list[QPushButton] = []

        for i, label in enumerate(field.labels):

            btn = QPushButton(str(label))

            btn.setProperty(
                "cron_value",
                field.values[i],
            )

            btn.setCheckable(True)
            btn.toggled.connect(self._selection_changed)

            if field.expanding:
                btn.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Fixed,
                )

            elif field.button_width:
                btn.setFixedWidth(
                    field.button_width
                )

            btn.setFixedHeight(
                field.button_height
            )

            layout.addWidget(
                btn,
                i // field.columns,
                i % field.columns,
            )

            buttons.append(btn)

        set_all = QPushButton("Set All")

        def _check_all() -> None:
            for button in buttons:
                button.setChecked(True)

        set_all.clicked.connect(_check_all)

        layout.addWidget(
            set_all,
            (len(field.labels) // field.columns) + 1,
            0,
            1,
            field.columns,
        )

        group.buttons = buttons

        return group

    def _make_months_group(self) -> CronButtonGroup:
        group = self._make_grid_group(MONTHS)
        return group

    def _make_days_group(self) -> CronButtonGroup:
        return self._make_grid_group(DAYS)

    def _make_weekdays_group(self) -> CronButtonGroup:
        return self._make_grid_group(WEEKDAYS)

    def _make_hours_group(self) -> CronButtonGroup:
        return self._make_grid_group(HOURS)

    def _make_minutes_group(self) -> MinuteGroup:
        group = MinuteGroup()
        layout = QVBoxLayout(group)

        grid = self._make_grid_group(MINUTES, show_title=False)

        layout.addWidget(grid)

        layout.addWidget(QLabel("Preselection:"))

        combo = QComboBox()
        for index, preset in enumerate(PRESETS):
            combo.addItem(preset.name, preset)

            combo.setItemData(index, preset.tooltip, Qt.ItemDataRole.ToolTipRole)
        combo.setToolTip("Quickly select common minute intervals")

        layout.addWidget(combo)

        combo.currentIndexChanged.connect(self._preset_changed)

        group.minute_grid = grid
        group.minute_preset = combo

        return group

    def _preset_changed(self, index: int):
        preset = self.minutes_group.minute_preset.currentData()

        if preset.interval == 0:
            return

        for btn in self.minutes_group.minute_grid.buttons:
            value = int(btn.property("cron_value"))
            btn.setChecked(preset.applies(value))
    def _selected_values(
        self,
        buttons: list[QPushButton],
    ) -> str:
    
        values = [
            str(btn.property("cron_value"))
            for btn in buttons
            if btn.isChecked()
        ]
        if len(values) == len(buttons):
            return "*"

        return ",".join(values)
    def _selection_changed(self, checked: bool) -> None:

        if not self._loading_schedule:
            self.schedule_changed.emit()

    def set_schedule(
        self,
        schedule: ScheduleSelection,
    ) -> None:

        def apply_selection(
            buttons: list[QPushButton],
            expression: str,
        ) -> None:

            selected = set(expression.split(","))

            for btn in buttons:
                value = str(btn.property("cron_value"))

                btn.setChecked(
                    expression == "*" or value in selected
                )

        apply_selection(
            self.months_group.buttons,
            schedule.month,
        )

        apply_selection(
            self.days_group.buttons,
            schedule.dom,
        )

        apply_selection(
            self.weekdays_group.buttons,
            schedule.dow,
        )

        apply_selection(
            self.hours_group.buttons,
            schedule.hour,
        )

        apply_selection(
            self.minutes_group.minute_grid.buttons,
            schedule.minute,
        )
    
    def get_schedule(self) -> ScheduleSelection:

        return ScheduleSelection(
            minute=self._selected_values(
                self.minutes_group.minute_grid.buttons
            ),
            hour=self._selected_values(
                self.hours_group.buttons
            ),
            dom=self._selected_values(
                self.days_group.buttons
            ),
            month=self._selected_values(
                self.months_group.buttons
            ),
            dow=self._selected_values(
                self.weekdays_group.buttons
            ),
        )
    
    def clear_schedule(self) -> None:

        for group in (
            self.months_group,
            self.days_group,
            self.weekdays_group,
            self.hours_group,
            self.minutes_group.minute_grid,
        ):
            for btn in group.buttons:
                btn.setChecked(False)
            
    def set_calendar_enabled(
        self,
        enabled: bool,
    ) -> None:

        self._calendar_enabled = enabled
        self._update_enabled_state()
    
    def set_date_enabled(
        self,
        enabled: bool,
    ) -> None:

        self._date_enabled = enabled
        self._update_enabled_state()

    def _update_enabled_state(self) -> None:

        calendar = self._calendar_enabled
        date = self._date_enabled

        self.months_group.setEnabled(calendar and date)
        self.days_group.setEnabled(calendar and date)
        self.weekdays_group.setEnabled(calendar and date)

        self.hours_group.setEnabled(calendar)
        self.minutes_group.setEnabled(calendar)
            