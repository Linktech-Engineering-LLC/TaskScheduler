# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""Tests for systemd Timer option duration validation."""

import pytest

from TaskScheduler.systemd.timer_editor_panel import TimerEditorPanel


@pytest.fixture
def panel(qapp):
    widget = TimerEditorPanel()
    yield widget
    widget.close()


@pytest.fixture
def validator():
    """Deterministic duration validator for GUI tests."""

    valid_values = {
        "0",
        "30s",
        "1min",
        "5min",
        "10min",
        "1h",
    }

    def validate(value: str) -> tuple[bool, str]:
        if value in valid_values:
            return True, ""

        return False, f"Invalid duration: {value}"

    return validate


def test_valid_timer_durations(panel, validator):
    panel.timespan_validator = validator

    panel.accuracy_edit.setText("30s")
    panel.delay_edit.setText("5min")
    panel.randomized_offset_edit.setText("1h")

    valid, message = panel.validate_timer_durations()

    assert valid is True
    assert message == ""


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("accuracy_edit", "invalid"),
        ("delay_edit", "abc"),
        ("randomized_offset_edit", "tomorrow"),
    ],
)
def test_invalid_timer_duration(
    panel,
    validator,
    field,
    invalid_value,
):
    panel.timespan_validator = validator

    getattr(panel, field).setText(invalid_value)

    valid, message = panel.validate_timer_durations()

    assert valid is False
    assert "Invalid duration" in message


def test_empty_durations_are_allowed(panel, validator):
    panel.timespan_validator = validator

    panel.accuracy_edit.clear()
    panel.delay_edit.clear()
    panel.randomized_offset_edit.clear()

    valid, message = panel.validate_timer_durations()

    assert valid is True
    assert message == ""


def test_missing_validator_is_rejected(panel):
    panel.timespan_validator = None

    panel.accuracy_edit.setText("5min")

    valid, message = panel.validate_timer_durations()

    assert valid is False
    assert "not configured" in message


def test_validator_exception_is_reported(panel):
    def failing_validator(value: str) -> tuple[bool, str]:
        raise RuntimeError("Validation backend unavailable")

    panel.timespan_validator = failing_validator
    panel.accuracy_edit.setText("5min")

    valid, message = panel.validate_timer_durations()

    assert valid is False
    assert "AccuracySec" in message
    assert "Validation backend unavailable" in message