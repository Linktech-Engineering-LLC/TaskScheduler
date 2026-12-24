# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
File: tests/systemd/test_service_editor_panel.py
Description: Tests for ServiceEditorPanel model round-trip behavior.
"""

from pathlib import Path

from TaskScheduler.systemd.models import SystemdServiceUnit
from TaskScheduler.systemd.service_editor_panel import ServiceEditorPanel


def test_service_options_round_trip(qtbot):
    original = SystemdServiceUnit(
        name="backup.service",
        fragment_path=Path("/tmp/backup.service"),
        type="oneshot",
        exec_start=["/usr/local/bin/backup.sh"],
        restart="on-failure",
        restart_sec="5s",
        timeout_start_sec="15min",
        runtime_max_sec="1h",
        standard_output="journal",
        standard_error="inherit",
    )

    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    panel.set_service(original)

    restored = panel.get_service()

    assert restored.restart == original.restart
    assert restored.restart_sec == original.restart_sec
    assert restored.timeout_start_sec == original.timeout_start_sec
    assert restored.runtime_max_sec == original.runtime_max_sec
    assert restored.standard_output == original.standard_output
    assert restored.standard_error == original.standard_error

    assert restored.name == original.name
    assert restored.fragment_path == original.fragment_path
    assert restored.exec_start == original.exec_start


def test_service_options_empty_by_default(qtbot):
    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    service = panel.get_service()

    assert service.restart is None
    assert service.restart_sec is None
    assert service.timeout_start_sec is None
    assert service.runtime_max_sec is None
    assert service.standard_output is None
    assert service.standard_error is None


def test_service_options_update(qtbot):
    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    panel.service_options_editor.set_values({
        "Restart": "on-failure",
        "RestartSec": "10s",
        "StandardOutput": "journal",
    })

    service = panel.get_service()

    assert service.restart == "on-failure"
    assert service.restart_sec == "10s"
    assert service.standard_output == "journal"
    
def test_service_options_preserve_existing_metadata(qtbot):
    original = SystemdServiceUnit(
        name="maintenance.service",
        fragment_path=Path("/tmp/maintenance.service"),
        description="Maintenance task",
        type="oneshot",
        exec_start=["/usr/local/bin/maintenance.sh"],
        exec_start_pre=["/usr/local/bin/prepare.sh"],
        exec_start_post=["/usr/local/bin/cleanup.sh"],
        unsupported_directives={
            "Service.PrivateTmp": ["yes"],
            "Unit.After": ["network-online.target"],
        },
        nice=5,
        cpu_weight=200,
        io_weight=300,
        memory_max="512M",
    )

    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    panel.set_service(original)

    # Modify an option through the parameter editor.
    options = panel.service_options_editor.get_values()

    options.update({
        "Restart": "on-failure",
        "RestartSec": "10s",
    })

    panel.service_options_editor.set_values(options)

    restored = panel.get_service()
    # Resource settings must survive Service Options editing.
    assert restored.nice == original.nice
    assert restored.cpu_weight == original.cpu_weight
    assert restored.io_weight == original.io_weight
    assert restored.memory_max == original.memory_max
    # Existing identity and metadata must survive.
    assert restored.name == original.name
    assert restored.fragment_path == original.fragment_path
    assert restored.description == original.description

    # Existing execution commands must survive.
    assert restored.exec_start == original.exec_start
    assert restored.exec_start_pre == original.exec_start_pre
    assert restored.exec_start_post == original.exec_start_post

    # Unsupported directives must remain untouched.
    assert (
        restored.unsupported_directives
        == original.unsupported_directives
    )

    # Newly configured options must be applied.
    assert restored.restart == "on-failure"
    assert restored.restart_sec == "10s"

def test_service_options_can_be_cleared(qtbot):
    original = SystemdServiceUnit(
        name="backup.service",
        fragment_path=Path("/tmp/backup.service"),
        type="oneshot",
        exec_start=["/usr/local/bin/backup.sh"],
        restart="on-failure",
        restart_sec="10s",
        timeout_start_sec="15min",
        runtime_max_sec="1h",
        standard_output="journal",
        standard_error="inherit",
    )

    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    # Load existing service options.
    panel.set_service(original)

    # Clear all configured Service Options.
    panel.service_options_editor.set_values({})

    restored = panel.get_service()

    assert restored.restart is None
    assert restored.restart_sec is None
    assert restored.timeout_start_sec is None
    assert restored.runtime_max_sec is None
    assert restored.standard_output is None
    assert restored.standard_error is None

    # Core service configuration must remain intact.
    assert restored.name == original.name
    assert restored.fragment_path == original.fragment_path
    assert restored.type == original.type
    assert restored.exec_start == original.exec_start    

def test_command_lists_round_trip(qtbot):
    original = SystemdServiceUnit(
        name="backup.service",
        fragment_path=Path("/tmp/backup.service"),
        type="oneshot",
        exec_start=["/usr/local/bin/backup.sh"],
        exec_start_pre=[
            "/usr/local/bin/check.sh",
            "/usr/local/bin/prepare.sh",
        ],
        exec_start_post=[
            "/usr/local/bin/notify.sh",
            "/usr/local/bin/cleanup.sh",
        ],
    )

    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    panel.set_service(original)
    restored = panel.get_service()

    assert restored.exec_start_pre == original.exec_start_pre
    assert restored.exec_start_post == original.exec_start_post


def test_command_lists_can_be_cleared(qtbot):
    original = SystemdServiceUnit(
        name="backup.service",
        fragment_path=Path("/tmp/backup.service"),
        type="oneshot",
        exec_start=["/usr/local/bin/backup.sh"],
        exec_start_pre=["/usr/local/bin/prepare.sh"],
        exec_start_post=["/usr/local/bin/cleanup.sh"],
    )

    panel = ServiceEditorPanel()
    qtbot.addWidget(panel)

    panel.set_service(original)

    panel.service_options_editor.set_values({})

    restored = panel.get_service()

    assert restored.exec_start_pre == []
    assert restored.exec_start_post == []