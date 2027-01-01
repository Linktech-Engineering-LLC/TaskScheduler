# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2027-01-01
 Modified: 2027-01-01
 File: tests/views/test_systemd_view_staging.py
 Version: 1.0.0
 Description: Description of this module
"""
from dataclasses import replace
from unittest.mock import MagicMock

import pytest

from TaskScheduler.cron import CronEntry
from TaskScheduler.environment import (
    EnvironmentVariable,
    EnvironmentVariableEditor,
)
from TaskScheduler.models import StageFlags, Staging
from TaskScheduler.views.systemd_view import SystemdView


@pytest.fixture
def view(qapp, monkeypatch):
    """
    Construct an isolated SystemdView for staging tests.
    """

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.SystemdManager",
        MagicMock,
    )

    widget = SystemdView(
        config={},
        logctx=None,
        staging=Staging(),
    )

    yield widget

    widget.close()


def test_new_environment_staging(view, monkeypatch):
    variable = EnvironmentVariable(
        name="MAILTO",
        value="",
        comment="Disable cron email",
        enabled=True,
    )

    monkeypatch.setattr(
        EnvironmentVariableEditor,
        "exec",
        lambda self: True,
    )

    monkeypatch.setattr(
        EnvironmentVariableEditor,
        "get_variable",
        lambda self: variable,
    )

    view.new_env_job()

    assert len(view.staging.cron.environment) == 1

    staged = view.staging.cron.environment[0]

    assert staged.change == StageFlags.CREATED
    assert staged.original is None
    assert staged.proposed == variable

    assert len(view.environment_rows) == 1
    assert len(view.environment_session_ids) == 1

    assert (
        view.environment_session_ids[0]
        == staged.session_id
    )


def test_new_cron_staging(view, monkeypatch):
    entry = CronEntry(
        minute="0",
        hour="8",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/backup",
    )

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.CronJobEditor.exec",
        lambda self: True,
    )

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.CronJobEditor.get_cron_entry",
        lambda self: entry,
    )

    view.new_cron_job()

    assert len(view.staging.cron.tasks) == 1

    staged = view.staging.cron.tasks[0]

    assert staged.change == StageFlags.CREATED
    assert staged.original is None
    assert staged.proposed == entry

    assert len(view.cron_rows) == 1
    assert len(view.cron_session_ids) == 1

    assert view.cron_session_ids[0] == staged.session_id

def test_edit_existing_cron_staging(view, monkeypatch):
    original = CronEntry(
        minute="0",
        hour="8",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/backup",
    )

    view.populate(
        cron_tasks=[original],
        environment_variables=[],
        systemd_timers=[],
    )

    session_id = view.cron_session_ids[0]

    modified = replace(original, hour="9")
    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.CronJobEditor.exec",
        lambda self: True,
    )

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.CronJobEditor.get_cron_entry",
        lambda self: modified,
    )

    monkeypatch.setattr(
        view.cron_table,
        "selected_row",
        lambda: 0,
    )

    view.edit_cron_job()

    assert len(view.staging.cron.tasks) == 1

    staged = view.staging.cron.tasks[0]

    assert staged.session_id == session_id
    assert staged.change == StageFlags.MODIFIED
    assert staged.original == original
    assert staged.proposed == modified

    assert view.cron_rows[0] == modified

    loaded = view.loaded_cron.get(session_id)
    assert loaded is not None
    assert loaded.schedule == original
def test_edit_environment_variable(view, monkeypatch):
    """
    Verify editing an existing environment variable.

    Uses in-memory test data and does not modify
    the system environment or installed crontab.
    """

    original = EnvironmentVariable(
        name="MAILTO",
        value="root",
        comment="Cron notifications",
        enabled=True,
    )

    modified = replace(
        original,
        value="admin@example.com",
    )

    # Load the original environment variable.
    view.populate(
        cron_tasks=[],
        environment_variables=[original],
        systemd_timers=[],
    )

    # Simulate selecting the existing variable.
    monkeypatch.setattr(
        view.environment_table,
        "selected_variable",
        lambda rows: rows[0],
    )

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    # Simulate accepting the editor.
    monkeypatch.setattr(
        EnvironmentVariableEditor,
        "exec",
        lambda self: True,
    )

    monkeypatch.setattr(
        EnvironmentVariableEditor,
        "get_variable",
        lambda self: modified,
    )

    view.edit_env_job()

    # Verify the working collection was updated.
    assert len(view.environment_rows) == 1
    assert view.environment_rows[0] == modified

    # Verify the original loaded state remains intact.
    session_id = view.environment_session_ids[0]

    loaded = view.loaded_environment.get(session_id)

    assert loaded is not None
    assert loaded.schedule == original

    # The existing implementation marks Cron dirty.
    assert view.cron_dirty