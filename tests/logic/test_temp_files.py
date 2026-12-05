# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-02
 Modified: 2026-12-02
 File: tests/logic/test_temp_files.py
 Version: 1.0.0
 Description: Description of this module
"""
from unittest.mock import MagicMock


def test_write_empty_crontab(
    cron_manager,
):

    success, path = (
        cron_manager.write_crontab_file(
            [],
            [],
        )
    )

    assert success

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as handle:

        contents = handle.read()

    assert contents == "\n"
    
def test_archive_crontab(
    cron_manager,
):

    cron_manager.archive_manager.should_archive = (
        MagicMock(
            return_value=True
        )
    )

    cron_manager.archive_manager.archive = (
        MagicMock()
    )

    cron_manager._archive_crontab(
        user="doug",
        lines=["* * * * * echo test"],
    )

    cron_manager.archive_manager.archive.assert_called_once()