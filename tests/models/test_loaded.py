# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
Package: TaskScheduler
Author: Leon McClatchey
Company: Linktech Engineering LLC
Created: 2026-12-31
File: tests/models/test_loaded.py
Version: 1.0.0
Description: Unit tests for LoadedSchedule and LoadedCollection.
"""

import pytest

from TaskScheduler.models.loaded import (
    LoadedCollection,
    LoadedSchedule,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def schedules() -> list[str]:
    return [
        "0 2 * * * /usr/local/bin/backup",
        "0 3 * * * /usr/local/bin/cleanup",
        "0 4 * * * /usr/local/bin/report",
    ]


@pytest.fixture
def loaded_collection(
    schedules: list[str],
) -> LoadedCollection[str]:
    collection: LoadedCollection[str] = LoadedCollection()
    collection.load(schedules)
    return collection


# ---------------------------------------------------------------------------
# Initial state
# ---------------------------------------------------------------------------


def test_initial_collection_is_empty() -> None:
    collection: LoadedCollection[str] = LoadedCollection()

    assert collection.entries == []


def test_load_empty_collection() -> None:
    collection: LoadedCollection[str] = LoadedCollection()

    collection.load([])

    assert collection.entries == []


# ---------------------------------------------------------------------------
# Loading schedules
# ---------------------------------------------------------------------------


def test_load_creates_entries(
    loaded_collection: LoadedCollection[str],
    schedules: list[str],
) -> None:
    assert len(loaded_collection.entries) == len(schedules)

    assert [
        entry.schedule
        for entry in loaded_collection.entries
    ] == schedules


def test_load_assigns_session_ids(
    loaded_collection: LoadedCollection[str],
) -> None:
    ids = [
        entry.session_id
        for entry in loaded_collection.entries
    ]

    assert all(ids)
    assert len(ids) == len(set(ids))


def test_identical_schedules_have_distinct_ids() -> None:
    collection: LoadedCollection[str] = LoadedCollection()

    collection.load([
        "0 2 * * * backup",
        "0 2 * * * backup",
    ])

    first = collection.at(0)
    second = collection.at(1)

    assert first.schedule == second.schedule
    assert first.session_id != second.session_id


# ---------------------------------------------------------------------------
# Lookup
# ---------------------------------------------------------------------------


def test_get_existing_schedule(
    loaded_collection: LoadedCollection[str],
) -> None:
    expected = loaded_collection.at(1)

    actual = loaded_collection.get(expected.session_id)

    assert actual is expected


def test_get_unknown_schedule(
    loaded_collection: LoadedCollection[str],
) -> None:
    assert loaded_collection.get("unknown-session-id") is None


def test_at_returns_correct_entry(
    loaded_collection: LoadedCollection[str],
    schedules: list[str],
) -> None:
    for index, schedule in enumerate(schedules):
        assert loaded_collection.at(index).schedule == schedule


@pytest.mark.parametrize(
    "index",
    [-1, 3, 100],
)
def test_at_invalid_index(
    loaded_collection: LoadedCollection[str],
    index: int,
) -> None:
    if index == -1:
        # Python lists support negative indexing.
        assert loaded_collection.at(index) is loaded_collection.entries[-1]
    else:
        with pytest.raises(IndexError):
            loaded_collection.at(index)


# ---------------------------------------------------------------------------
# Session identity stability
# ---------------------------------------------------------------------------


def test_session_id_stable_during_lookup(
    loaded_collection: LoadedCollection[str],
) -> None:
    entry = loaded_collection.at(0)
    session_id = entry.session_id

    assert loaded_collection.get(session_id) is entry
    assert loaded_collection.at(0).session_id == session_id


def test_session_id_independent_of_schedule_contents(
    loaded_collection: LoadedCollection[str],
) -> None:
    entry = loaded_collection.at(0)
    session_id = entry.session_id

    # Replace the schedule payload without changing identity.
    entry.schedule = "modified schedule"

    assert entry.session_id == session_id
    assert loaded_collection.get(session_id) is entry


def test_reordering_preserves_session_ids(
    loaded_collection: LoadedCollection[str],
) -> None:
    first = loaded_collection.at(0)
    session_id = first.session_id

    loaded_collection.entries.reverse()

    assert loaded_collection.get(session_id) is first
    assert loaded_collection.at(2) is first


# ---------------------------------------------------------------------------
# Reload behavior
# ---------------------------------------------------------------------------


def test_reload_replaces_entries(
    loaded_collection: LoadedCollection[str],
) -> None:
    """Reloading replaces entries and generates new session IDs."""

    old_ids = {
        entry.session_id
        for entry in loaded_collection.entries
    }

    loaded_collection.load(["replacement-a", "replacement-b"])

    new_ids = {
        entry.session_id
        for entry in loaded_collection.entries
    }

    assert len(loaded_collection.entries) == 2

    assert [
        entry.schedule
        for entry in loaded_collection.entries
    ] == ["replacement-a", "replacement-b"]

    assert old_ids.isdisjoint(new_ids)

def test_loaded_schedule_fields() -> None:
    entry = LoadedSchedule(
        session_id="test-session",
        schedule="test schedule",
    )

    assert entry.session_id == "test-session"
    assert entry.schedule == "test schedule"

def test_reload_discards_old_session_ids(
    loaded_collection: LoadedCollection[str],
) -> None:
    old_id = loaded_collection.at(0).session_id

    loaded_collection.load([
        "replacement schedule",
    ])

    assert loaded_collection.get(old_id) is None


# ---------------------------------------------------------------------------
# Clearing
# ---------------------------------------------------------------------------


def test_clear_removes_entries(
    loaded_collection: LoadedCollection[str],
) -> None:
    loaded_collection.clear()

    assert loaded_collection.entries == []


def test_clear_invalidates_lookup(
    loaded_collection: LoadedCollection[str],
) -> None:
    session_id = loaded_collection.at(0).session_id

    loaded_collection.clear()

    assert loaded_collection.get(session_id) is None


# ---------------------------------------------------------------------------
# Instance isolation
# ---------------------------------------------------------------------------


def test_collections_are_independent() -> None:
    first: LoadedCollection[str] = LoadedCollection()
    second: LoadedCollection[str] = LoadedCollection()

    first.load(["schedule"])

    assert len(first.entries) == 1
    assert second.entries == []

