# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""GUI round-trip tests for systemd timer configuration."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from TaskScheduler.systemd.models import (
    SystemdScheduleDescriptor,
    SystemdTimerUnit,
)
from TaskScheduler.systemd.timer_editor_panel import TimerEditorPanel


@pytest.fixture(scope="module")
def app():
    """Provide a Qt application for widget tests."""
    instance = QApplication.instance()

    if instance is None:
        instance = QApplication([])

    return instance


@pytest.fixture
def panel(app):
    """Create a fresh Timer editor panel."""
    widget = TimerEditorPanel()
    yield widget
    widget.close()


def make_schedule(
    timer: SystemdTimerUnit,
) -> SystemdScheduleDescriptor:
    """Construct the descriptor required by set_timer()."""

    return SystemdScheduleDescriptor(
        calendar=timer.on_calendar.copy(),
        calendar_comments=[],
        monotonic=timer.monotonic.copy(),
        monotonic_comments=[],
        accuracy_sec=timer.accuracy_sec,
        randomized_delay_sec=timer.randomized_delay_sec,
        persistent=timer.persistent,
        unit_state="enabled",
        load_state="active",
        fragment_path=timer.fragment_path,
        dropins=[],
        source_path=None,
        generated_by=None,
        comments=[],
        timer_section_comments=[],
        schedule_comments={},
    )


def make_timer(name: str = "backup.timer") -> SystemdTimerUnit:
    """Construct a timer containing all editable options."""

    return SystemdTimerUnit(
        name=name,
        fragment_path=Path(f"/tmp/{name}"),
        description="Database backup",
        on_calendar=["daily", "Mon..Fri 08:30"],
        monotonic={
            "OnBootSec": "5min",
            "OnUnitActiveSec": "1h",
        },
        accuracy_sec="30s",
        randomized_delay_sec="10min",
        randomized_offset_sec="15min",
        persistent=True,
        fixed_random_delay=True,
        on_clock_change=True,
        on_timezone_change=True,
        wake_system=True,
        remain_after_elapse=False,
        unit="database-backup.service",
        next_run="tomorrow",
        last_run="yesterday",
        unsupported_directives={
            "Timer.CustomOption": ["preserved"]
        },
    )


def test_timer_options_roundtrip(panel):
    """Loading and retrieving a timer preserves its configuration."""

    original = make_timer()

    panel.set_timer(original, make_schedule(original))

    result = panel.get_timer()

    assert result == original


def test_timer_options_editing(panel):
    """Editing controls updates the returned timer model."""

    original = make_timer()

    panel.set_timer(original, make_schedule(original))

    panel.randomized_offset_edit.setText("25min")
    panel.fixed_random_delay_box.setChecked(False)
    panel.clock_change_box.setChecked(False)
    panel.timezone_change_box.setChecked(False)
    panel.wake_system_box.setChecked(False)

    index = panel.remain_after_elapse_combo.findData(True)
    panel.remain_after_elapse_combo.setCurrentIndex(index)

    panel.activated_unit_edit.setText("other.service")

    result = panel.get_timer()

    assert result.randomized_offset_sec == "25min"
    assert result.fixed_random_delay is False
    assert result.on_clock_change is False
    assert result.on_timezone_change is False
    assert result.wake_system is False
    assert result.remain_after_elapse is True
    assert result.unit == "other.service"


def test_timer_options_clear(panel):
    """Optional timer values can be cleared."""

    original = make_timer()

    panel.set_timer(original, make_schedule(original))

    panel.accuracy_edit.clear()
    panel.delay_edit.clear()
    panel.randomized_offset_edit.clear()
    panel.activated_unit_edit.clear()

    panel.remain_after_elapse_combo.setCurrentIndex(0)

    result = panel.get_timer()

    assert result.accuracy_sec is None
    assert result.randomized_delay_sec is None
    assert result.randomized_offset_sec is None
    assert result.unit is None
    assert result.remain_after_elapse is None


def test_timer_metadata_preservation(panel):
    """Editing timer options must not discard unrelated metadata."""

    original = make_timer()

    panel.set_timer(original, make_schedule(original))

    panel.randomized_offset_edit.setText("20min")

    result = panel.get_timer()

    assert result.name == original.name
    assert result.fragment_path == original.fragment_path
    assert result.description == original.description
    assert result.next_run == original.next_run
    assert result.last_run == original.last_run
    assert (
        result.unsupported_directives
        == original.unsupported_directives
    )


def test_switching_timers_clears_previous_values(panel):
    """Loading another timer must replace the previous timer's state."""

    first = make_timer("first.timer")

    second = SystemdTimerUnit(
        name="second.timer",
        fragment_path=Path("/tmp/second.timer"),
    )

    panel.set_timer(first, make_schedule(first))
    panel.set_timer(second, make_schedule(second))

    result = panel.get_timer()

    assert result.name == "second.timer"
    assert result.on_calendar == []
    assert result.monotonic == {}
    assert result.randomized_offset_sec is None
    assert result.fixed_random_delay is False
    assert result.on_clock_change is False
    assert result.on_timezone_change is False
    assert result.wake_system is False
    assert result.remain_after_elapse is None
    assert result.unit is None