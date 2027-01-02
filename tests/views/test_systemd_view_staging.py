# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2027-01-01
 Modified: 2027-01-02
 File: tests/views/test_systemd_view_staging.py
 Version: 1.0.0
Description: Tests Cron task and environment variable staging
             through SystemdView, including creation, modification,
             deletion, toggling, and change reversion.
"""

from dataclasses import replace
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QMessageBox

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

    # Verify the modification was staged.
    assert len(view.staging.cron.environment) == 1

    staged = view.staging.cron.environment[0]

    assert staged.session_id == session_id
    assert staged.change == StageFlags.MODIFIED
    assert staged.original == original
    assert staged.proposed == modified

    assert view.staging.cron.dirty
    assert view.cron_dirty
def test_delete_environment_staging(view, monkeypatch):
    original = EnvironmentVariable(
        name="MAILTO",
        value="root",
        enabled=True,
    )

    view.populate(
        cron_tasks=[],
        environment_variables=[original],
        systemd_timers=[],
    )

    session_id = view.environment_session_ids[0]

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.QMessageBox.question",
        lambda *args, **kwargs: (
            QMessageBox.StandardButton.Yes
        ),
    )

    view.delete_env_job()

    assert len(view.staging.cron.environment) == 1

    staged = view.staging.cron.environment[0]

    assert staged.session_id == session_id
    assert staged.change == StageFlags.DELETED
    assert staged.original == original
    assert staged.proposed is None

    assert view.environment_rows == []
    assert view.environment_session_ids == []

    assert view.staging.cron.dirty
def test_toggle_environment_staging(view, monkeypatch):
    original = EnvironmentVariable(
        name="MAILTO",
        value="root",
        enabled=True,
    )

    view.populate(
        cron_tasks=[],
        environment_variables=[original],
        systemd_timers=[],
    )

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    view.toggle_env_job()

    assert len(view.staging.cron.environment) == 1

    staged = view.staging.cron.environment[0]

    assert staged.change == StageFlags.MODIFIED
    assert staged.original.enabled is True
    assert staged.proposed.enabled is False

    assert view.environment_rows[0].enabled is False
def test_toggle_environment_twice_clears_staging(
    view,
    monkeypatch,
):
    original = EnvironmentVariable(
        name="MAILTO",
        value="root",
        enabled=True,
    )

    view.populate(
        cron_tasks=[],
        environment_variables=[original],
        systemd_timers=[],
    )

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    view.toggle_env_job()
    view.toggle_env_job()

    assert view.staging.cron.environment == []
    assert not view.staging.cron.dirty
    assert not view.cron_dirty

    assert view.environment_rows[0] == original
def test_new_environment_deleted_before_install(
    view,
    monkeypatch,
):
    """Deleting a newly created variable cancels its staging."""

    variable = EnvironmentVariable(
        name="MAILTO",
        value="root",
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

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    monkeypatch.setattr(
        "TaskScheduler.views.systemd_view.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    view.delete_env_job()

    assert view.staging.cron.environment == []
    assert view.environment_rows == []
    assert view.environment_session_ids == []
    assert not view.staging.cron.dirty
    assert not view.cron_dirty
def test_cron_dirty_with_task_and_environment_changes(
    view,
    monkeypatch,
):
    """
    Cron remains dirty while either task or environment
    changes are staged.
    """

    task = CronEntry(
        minute="0",
        hour="8",
        dom="*",
        month="*",
        dow="*",
        command="/usr/local/bin/backup",
    )

    variable = EnvironmentVariable(
        name="MAILTO",
        value="root",
        enabled=True,
    )

    view.populate(
        cron_tasks=[task],
        environment_variables=[variable],
        systemd_timers=[],
    )

    monkeypatch.setattr(
        view.cron_table,
        "selected_row",
        lambda: 0,
    )

    monkeypatch.setattr(
        view.environment_table,
        "selected_row",
        lambda: 0,
    )

    # Stage changes in both collections.
    view.toggle_cron_job()
    view.toggle_env_job()

    assert len(view.staging.cron.tasks) == 1
    assert len(view.staging.cron.environment) == 1
    assert view.staging.cron.dirty

    # Revert only the environment change.
    view.toggle_env_job()

    assert view.staging.cron.environment == []
    assert len(view.staging.cron.tasks) == 1

    # Cron must remain dirty because the task is modified.
    assert view.staging.cron.dirty
    assert view.cron_dirty