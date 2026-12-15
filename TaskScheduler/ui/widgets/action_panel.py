# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-15
 Modified: 2026-12-15
 File: TaskScheduler/ui/widgets/action_panel.py
 Version: 1.0.0
 Description: Description of this module
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QPushButton


class ActionPanel(QGroupBox):
    saveRequested = Signal()
    reloadRequested = Signal()
    historyRequested = Signal()
    
    def __init__(self, parent=None):
        super().__init__("Actions", parent)

        layout = QHBoxLayout(self)

        self.btn_save = QPushButton("&Save")
        self.btn_reload = QPushButton("Re&load")
        self.btn_history = QPushButton("&History")

        layout.addStretch()
        layout.addWidget(self.btn_save)
        layout.addWidget(self.btn_reload)
        layout.addWidget(self.btn_history)
        layout.addStretch()

        self.btn_save.setToolTip("Save the current scheduler configuration")
        self.btn_reload.setToolTip("Reload the current Schedule")
        self.btn_history.setToolTip("View Schedules in History")
        
        self.btn_save.clicked.connect(self.saveRequested.emit)
        self.btn_reload.clicked.connect(self.reloadRequested.emit)
        self.btn_history.clicked.connect(self.historyRequested.emit)

    def set_dirty(self, dirty: bool) -> None:
        self.btn_save.setEnabled(dirty)