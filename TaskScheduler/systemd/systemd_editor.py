# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-20
 Modified: 2026-12-28
 File: TaskScheduler/systemd/systemd_editor.py
 Version: 1.0.0
 Description: Description of this module
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from .models import (
    SystemdScheduleDescriptor,
    SystemdTask,
)
from .service_editor_panel import ServiceEditorPanel
from .timer_editor_panel import TimerEditorPanel


class SystemdJobEditor(QDialog):

    validationRequested = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Systemd Task Editor")
        self.setMinimumWidth(1150)
        self.resize(1150, 540)
        main = QVBoxLayout(self)

        # --------------------------------------------------
        # Identity Panel
        # --------------------------------------------------

        identity_group = QGroupBox("Task Identity")
        identity_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )
        identity_layout = QVBoxLayout(identity_group)

        identity_splitter = QSplitter(Qt.Orientation.Horizontal)
        identity_splitter.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Maximum,
        )
        identity_splitter.setHandleWidth(8)

        identity_splitter.setStyleSheet("""
            QSplitter::handle:horizontal {
                background-color: palette(mid);
                border-left: 1px solid palette(dark);
                border-right: 1px solid palette(light);
            }

            QSplitter::handle:horizontal:hover {
                background-color: palette(highlight);
            }
        """)

        # --------------------------------------------------
        # Left: Name / Description
        # --------------------------------------------------

        identity_left = QWidget()
        left_layout = QFormLayout(identity_left)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Backup_Databases")
        self.name_edit.setToolTip(
            "Unique task name without spaces or a unit extension."
        )

        self.description_edit = QPlainTextEdit()

        self.description_edit.setPlaceholderText(
            "Description of the scheduled task"
        )

        # Approximately two lines of text
        line_height = self.description_edit.fontMetrics().lineSpacing()

        self.description_edit.setFixedHeight(
            line_height * 2 + 12
        )

        self.description_edit.setToolTip(
            "Describe the purpose of this task. "
            "Multiple lines are allowed. "
            "The description will be normalized when generating "
            "the systemd unit descriptions."
        )
        left_layout.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignTop
        )

        left_layout.addRow("Name:", self.name_edit)
        left_layout.addRow("Description:", self.description_edit)

        # --------------------------------------------------
        # Right: Timer State
        # --------------------------------------------------

        identity_right = QWidget()
        right_layout = QVBoxLayout(identity_right)

        right_layout.addWidget(QLabel("Timer State"))

        self.enabled_box = QCheckBox("Enabled")
        self.enabled_box.setToolTip(
            "Enable the timer to start automatically at boot."
        )

        self.active_box = QCheckBox("Active")
        self.active_box.setToolTip(
            "Start the timer when changes are applied."
        )

        right_layout.addWidget(self.enabled_box)
        right_layout.addWidget(self.active_box)
        right_layout.addStretch()

        # --------------------------------------------------
        # Assemble Identity Splitter
        # --------------------------------------------------

        identity_splitter.addWidget(identity_left)
        identity_splitter.addWidget(identity_right)

        identity_splitter.setChildrenCollapsible(False)
        identity_splitter.setStretchFactor(0, 3)
        identity_splitter.setStretchFactor(1, 1)

        identity_layout.addWidget(identity_splitter)

        identity_row = QHBoxLayout()

        identity_row.addStretch(1)
        identity_row.addWidget(identity_group, 2)
        identity_row.addStretch(1)

        main.addLayout(identity_row)

        # --------------------------------------------------
        # Service / Timer Splitter
        # --------------------------------------------------

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(8)

        splitter.setStyleSheet("""
            QSplitter::handle:horizontal {
                background-color: palette(mid);
                border-left: 1px solid palette(dark);
                border-right: 1px solid palette(light);
            }

            QSplitter::handle:horizontal:hover {
                background-color: palette(highlight);
            }
        """)

        self.service_panel = ServiceEditorPanel(self)
        self.timer_panel = TimerEditorPanel(self)

        # Current implementation supports user-level services.
        self.service_panel.set_scope(user_scope=True)

        splitter.addWidget(self.service_panel)
        splitter.addWidget(self.timer_panel)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)

        main.addWidget(splitter)

        # --------------------------------------------------
        # Dialog Buttons
        # --------------------------------------------------

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        main.addWidget(buttons)

        # --------------------------------------------------
        # Validation Signal
        # --------------------------------------------------

        self.timer_panel.validationRequested.connect(
            self.validationRequested.emit
        )
    def accept(self) -> None:
        """Accept the dialog only when timer configuration is valid."""

        if not self._validate_before_accept():
            return

        super().accept()
    def get_systemd_task(self) -> SystemdTask:
        """Build an unsaved SystemdTask from the editor."""

        timer = self.timer_panel.get_timer()
        service = self.service_panel.get_service()

        name = self.name_edit.text().strip()
        description = (
            self.description_edit.toPlainText().strip() or None
        )

        timer.name = f"{name}.timer"
        service.name = f"{name}.service"

        timer.description = description
        service.description = description

        schedule = SystemdScheduleDescriptor(
            calendar=timer.on_calendar.copy(),
            calendar_comments=[],
            monotonic=timer.monotonic.copy(),
            monotonic_comments=[],
            accuracy_sec=timer.accuracy_sec,
            randomized_delay_sec=timer.randomized_delay_sec,
            persistent=timer.persistent,
            unit_state="enabled" if self.enabled_box.isChecked() else "disabled",
            load_state="active" if self.active_box.isChecked() else "inactive",
            fragment_path=Path(),
            dropins=[],
            source_path=None,
            generated_by=None,
            comments=[],
            timer_section_comments=[],
            schedule_comments={},
        )

        return SystemdTask(
            timer=timer,
            service=service,
            schedule=schedule,
        )
        
    def show_validation_result(
        self,
        success: bool,
        message: str,
    ) -> None:
        """Forward calendar validation results to the timer panel."""

        self.timer_panel.show_validation_result(
            success,
            message,
        )    
    def _validate_before_accept(self) -> bool:
        """Validate timer configuration before accepting the dialog."""

        valid, message = self.timer_panel.validate_timer_durations()

        if not valid:
            QMessageBox.warning(
                self,
                "Invalid Timer Configuration",
                message,
            )
            return False

        return True
