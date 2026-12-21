# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-09-28
 Modified: 2026-12-21
 File: taskscheduler/cron_editor.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ..ui.widgets import ScheduleEditorWidget, ScheduleSelection
from .cron_entry import CronEntry


class CronJobEditor(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Add or Modify Scheduled Task")
        self.setModal(True)
        self.resize(750, 500)
        self.schedule_editor = ScheduleEditorWidget(self)

        main = QVBoxLayout(self)

        # --- Top section: command + comment + options ---
        top_group = QGroupBox("Task Details")
        top_layout = QGridLayout(top_group)

        # Command
        top_layout.addWidget(QLabel("Command:"), 0, 0)
        self.command_edit = QLineEdit()
        self.command_edit.setToolTip("Command to be executed per schedule")
        top_layout.addWidget(self.command_edit, 0, 1)

        # Comment
        top_layout.addWidget(QLabel("Comment:"), 1, 0)
        self.comment_edit = QLineEdit()
        self.comment_edit.setToolTip("Description of this Task")
        top_layout.addWidget(self.comment_edit, 1, 1)

        # Options
        opt_layout = QHBoxLayout()
        self.enable_box = QCheckBox("Enable this task")
        self.enable_box.setToolTip("Check to Enable this Task")
        self.boot_box = QCheckBox("Run at system bootup")
        self.boot_box.setToolTip("Check to run at system bootup")
        self.daily_box = QCheckBox("Run every day")
        self.daily_box.setToolTip("Check to run every day")
        opt_layout.addWidget(self.enable_box)
        opt_layout.addWidget(self.boot_box)
        opt_layout.addWidget(self.daily_box)

        top_layout.addLayout(opt_layout, 2, 0, 1, 2)
        main.addWidget(top_group)
        main.addWidget(self.schedule_editor)


        # --- OK / Cancel ---
        btns = QHBoxLayout()
        btns.addStretch()
        ok = QPushButton("OK")
        ok.setToolTip("Click to Save Changes")
        cancel = QPushButton("Cancel")
        cancel.setToolTip("Click to Abort Changes and Close Form")
        btns.addWidget(ok)
        btns.addWidget(cancel)
        main.addLayout(btns)

        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        self.daily_box.toggled.connect(self._daily_changed)
        self.boot_box.toggled.connect(self._boot_changed)
        self.update_controls()

    # Helper methods for compact grids

    def set_cron_entry(
        self,
        entry: CronEntry,
    ) -> None:

        self.entry = entry

        self.command_edit.setText(entry.command)
        self.comment_edit.setText(entry.comment)

        self.enable_box.setChecked(entry.enabled)
        self.daily_box.setChecked(entry.daily)
        self.boot_box.setChecked(entry.boot)

        self.schedule_editor.set_schedule(
            ScheduleSelection(
                minute=entry.minute,
                hour=entry.hour,
                dom=entry.dom,
                month=entry.month,
                dow=entry.dow,
            )
        )

        self.update_controls()
    
    def accept(self):

        if not self.command_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Command is required.")
            self.command_edit.setFocus()
            return

        if not self.comment_edit.text().strip():
            QMessageBox.warning(self, "Validation Error", "Comment is required.")
            self.comment_edit.setFocus()
            return

        self.entry = self.get_cron_entry()

        if not self.validate_entry(self.entry):
            return

        super().accept()

    def get_cron_entry(self) -> CronEntry:

        schedule = self.schedule_editor.get_schedule()

        reboot = self.boot_box.isChecked()
        daily = self.daily_box.isChecked()

        return CronEntry(
            minute="@reboot" if reboot else schedule.minute,
            hour="" if reboot else schedule.hour,
            dom="" if reboot else "*" if daily else schedule.dom,
            month="" if reboot else "*" if daily else schedule.month,
            dow="" if reboot else "*" if daily else schedule.dow,
            command=self.command_edit.text().strip(),
            comment=self.comment_edit.text().strip(),
            enabled=self.enable_box.isChecked(),
            daily=daily,
            boot=reboot,
        )
        
    def _daily_changed(self, checked):
        if checked:
            self.boot_box.setChecked(False)
        self.update_controls()

    def _boot_changed(self, checked):
        if checked:
            self.daily_box.setChecked(False)
        self.update_controls()

    def update_controls(self) -> None:

        daily = self.daily_box.isChecked()
        boot = self.boot_box.isChecked()

        self.schedule_editor.set_calendar_enabled(not boot)
        self.schedule_editor.set_date_enabled(not daily)
        
    def validate_entry(self, entry: CronEntry) -> bool:
        valid, message = entry.validate()

        if not valid:
            QMessageBox.warning(
                self,
                "Validation Error",
                message,
            )

        return valid
