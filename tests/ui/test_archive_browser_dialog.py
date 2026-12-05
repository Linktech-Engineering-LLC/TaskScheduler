# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-05
 Modified: 2026-12-05
 File: tests/ui/test_archive_browser_dialog.py
 Version: 1.0.0
 Description: Description of this module
"""
# tests/ui/test_archive_browser_dialog.py

from datetime import datetime
from pathlib import Path

from PythonTools.filesystems import (
    ArchiveEntry,
)

from TaskScheduler.ui.archive_browser_dialog import (
    ArchiveBrowserDialog,
)


class FakeArchiveManager:

    def load_archive(
        self,
        archive,
    ) -> list[str]:

        return [
            archive.filename,
        ]

def make_archive(
    name: str,
) -> ArchiveEntry:

    return ArchiveEntry(
        subsystem="cron",
        filename=name,
        path=Path(name),
        timestamp=datetime.now(),
        size=1024,
        compressed=False,
    )
    
def test_initial_archive_index(
    qtbot,
):

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[
            make_archive("a"),
            make_archive("b"),
            make_archive("c"),
        ],
    )

    qtbot.addWidget(dialog)

    assert dialog._archive_index == 0
    
def test_older_moves_forward(
    qtbot,
):

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[
            make_archive("a"),
            make_archive("b"),
            make_archive("c"),
        ],
    )

    dialog._show_older()

    assert dialog._archive_index == 1

def test_newer_moves_backward(
    qtbot,
):

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[
            make_archive("a"),
            make_archive("b"),
            make_archive("c"),
        ],
    )

    dialog._archive_index = 2

    dialog._show_newer()

    assert dialog._archive_index == 1
    
def test_newer_stops_at_zero(
    qtbot,
):

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[
            make_archive("a"),
        ],
    )

    dialog._show_newer()

    assert dialog._archive_index == 0
    
def test_older_stops_at_end(
    qtbot,
):

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[
            make_archive("a"),
            make_archive("b"),
        ],
    )

    dialog._archive_index = 1

    dialog._show_older()

    assert dialog._archive_index == 1
    
def test_install_selects_archive(
    qtbot,
):

    archive = make_archive("archive1")

    dialog = ArchiveBrowserDialog(
        archive_manager=FakeArchiveManager(),
        archives=[archive],
    )

    dialog._install_selected()

    assert (
        dialog.selected_archive
        is archive
    )