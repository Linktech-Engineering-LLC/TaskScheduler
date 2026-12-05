# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-05
 Modified: 2026-12-05
 File: TaskScheduler/ui/archive_browser_dialog.py
 Version: 1.0.0
 Description: Archive browser dialog
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from PythonTools.filesystems import (
    ArchiveEntry,
    ArchiveManager,
)


class ArchiveBrowserDialog(QDialog):

    def __init__(
        self,
        archive_manager: ArchiveManager,
        archives: list[ArchiveEntry],
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.archive_manager = archive_manager
        self._archives = archives
        self._archive_index = 0
        self._selected_archive: ArchiveEntry | None = None

        self.setWindowTitle("Archive Browser")
        self.resize(900, 700)

        #
        # Header
        #
        self.position_label = QLabel()
        self.filename_label = QLabel()
        self.timestamp_label = QLabel()
        self.metadata_label = QLabel()

        #
        # Preview
        #
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)

        #
        # Buttons
        #
        self.install_button = QPushButton("Install")
        self.newer_button = QPushButton("Newer")
        self.older_button = QPushButton("Older")
        self.cancel_button = QPushButton("Cancel")

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.install_button)
        button_layout.addStretch()
        button_layout.addWidget(self.newer_button)
        button_layout.addWidget(self.older_button)
        button_layout.addWidget(self.cancel_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.position_label)
        layout.addWidget(self.filename_label)
        layout.addWidget(self.timestamp_label)
        layout.addWidget(self.metadata_label)
        layout.addWidget(self.preview)
        layout.addLayout(button_layout)

        self.install_button.clicked.connect(
            self._install_selected
        )

        self.newer_button.clicked.connect(
            self._show_newer
        )

        self.older_button.clicked.connect(
            self._show_older
        )

        self.cancel_button.clicked.connect(
            self.reject
        )

        self._refresh()

    @property
    def selected_archive(
        self,
    ) -> ArchiveEntry | None:
        return self._selected_archive

    def _archive_text(
        self,
        archive: ArchiveEntry,
    ) -> str:
        """
        Load archive content and reconstruct
        the original text representation.

        Preserves trailing newline.
        """

        lines = self.archive_manager.load_archive(
            archive
        )

        return "\n".join(lines) + "\n"

    def _refresh(self) -> None:

        if not self._archives:

            self.position_label.setText(
                "No archives available"
            )

            self.filename_label.clear()
            self.timestamp_label.clear()
            self.metadata_label.clear()
            self.preview.clear()

            self.install_button.setEnabled(False)
            self.newer_button.setEnabled(False)
            self.older_button.setEnabled(False)

            return

        archive = self._archives[
            self._archive_index
        ]

        self.position_label.setText(
            f"Archive "
            f"{self._archive_index + 1} "
            f"of {len(self._archives)}"
        )

        self.filename_label.setText(
            archive.filename
        )

        self.timestamp_label.setText(
            archive.timestamp.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )

        self.metadata_label.setText(
            f"Subsystem: {archive.subsystem}"
            f" | "
            f"Size: {archive.size:,} bytes"
            f" | "
            f"{'Compressed' if archive.compressed else 'Uncompressed'}"
        )

        try:

            self.preview.setPlainText(
                self._archive_text(
                    archive
                )
            )

        except Exception as exc:

            self.preview.setPlainText(
                "Unable to load archive.\n\n"
                f"{exc}"
            )

        self.newer_button.setEnabled(
            self._archive_index > 0
        )

        self.older_button.setEnabled(
            self._archive_index
            < len(self._archives) - 1
        )

    def _show_newer(self) -> None:

        if self._archive_index <= 0:
            return

        self._archive_index -= 1

        self._refresh()

    def _show_older(self) -> None:

        if (
            self._archive_index
            >= len(self._archives) - 1
        ):
            return

        self._archive_index += 1

        self._refresh()

    def _install_selected(self) -> None:

        if not self._archives:
            return

        self._selected_archive = (
            self._archives[
                self._archive_index
            ]
        )

        self.accept()