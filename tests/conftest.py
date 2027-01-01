# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-02
 Modified: 2027-01-01
 File: tests/conftest.py
 Version: 1.0.0
 Description: Description of this module
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QApplication

from TaskScheduler.logic.cron_manager import (
    CronManager,
)


@pytest.fixture(scope="session")
def qapp():
    """
    Provide one QApplication for GUI tests.
    """
    app = QApplication.instance()

    if app is None:
        app = QApplication([])

    yield app
@pytest.fixture
def cron_config(tmp_path):
    return {
        "paths": {
            "temp_root": str(tmp_path),
            "backups": str(
                tmp_path / "backups"
            ),
        },
        "backups": {
            "cron": {
                "max_versions": 25,
                "compress": True,
            }
        },
        "features": {
            "cron": {
                "enabled": True,
            }
        },
    }


@pytest.fixture
def cron_manager(
    cron_config,
):
    return CronManager(
        config=cron_config,
        logctx={
            "level": "DEBUG",
        },
    )


@pytest.fixture
def mock_session():
    return MagicMock()


@pytest.fixture
def no_crontab_result():
    return SimpleNamespace(
        stdout="",
        stderr="no crontab for doug",
        returncode=1,
        msg="",
        code=1,
    )


@pytest.fixture
def successful_crontab_result():
    return SimpleNamespace(
        stdout="MAILTO=root\n",
        stderr="",
        returncode=0,
        msg="MAILTO=root\n",
        code=0,
    )

