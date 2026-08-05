"""Tests for the Mahjong tournament scheduler."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mahjong_match.exporter import (
    export_to_csv,
    export_to_json,
    export_to_txt,
)
from mahjong_match.generator import generate_schedule
from mahjong_match.validator import (
    validate_input_conditions,
    validate_schedule,
)


@pytest.fixture
def eight_player_names() -> list[str]:
    """Return eight sample player names."""
    return [
        "Alice",
        "Bob",
        "Charlie",
        "David",
        "Emma",
        "Frank",
        "Grace",
        "Henry",
    ]


@pytest.fixture
def valid_schedule(eight_player_names: list[str]):
    """Generate a reusable valid schedule."""
    return generate_schedule(
        player_names=eight_player_names,
        appearances_per_player=4,
        seed=2026,
        max_attempts=500,
    )


def test_generate_expected_number_of_matches(valid_schedule) -> None:
    """The match count should equal total seats divided by four."""
    assert valid_schedule.total_player_appearances == 32
    assert valid_schedule.expected_match_count == 8
    assert valid_schedule.actual_match_count == 8


def test_each_match_contains_four_unique_players(valid_schedule) -> None:
    """Every match should contain four different players."""
    for match in valid_schedule.matches:
        assert len(match.players) == 4
        assert len(set(match.player_ids)) == 4


def test_each_player_has_required_appearances(valid_schedule) -> None:
    """Every player should attend exactly four matches."""
    appearance_counts = valid_schedule.appearance_counts()

    assert set(appearance_counts.values()) == {4}


def test_player_match_number_summary(valid_schedule) -> None:
    """Each player's summary should list all attended matches."""
    summaries = valid_schedule.player_match_numbers()

    for match_numbers in summaries.values():
        assert len(match_numbers) == 4
        assert match_numbers == sorted(match_numbers)
        assert all(
            1 <= match_number <= valid_schedule.actual_match_count
            for match_number in match_numbers
        )


def test_generated_schedule_passes_validation(valid_schedule) -> None:
    """A generated schedule should pass complete validation."""
    result = validate_schedule(valid_schedule)

    assert result.is_valid is True
    assert result.errors == []


def test_same_seed_produces_same_schedule(
    eight_player_names: list[str],
) -> None:
    """Using the same seed should produce the same match order."""
    first_schedule = generate_schedule(
        player_names=eight_player_names,
        appearances_per_player=4,
        seed=12345,
        max_attempts=200,
    )

    second_schedule = generate_schedule(
        player_names=eight_player_names,
        appearances_per_player=4,
        seed=12345,
        max_attempts=200,
    )

    first_matches = [
        match.player_names
        for match in first_schedule.matches
    ]

    second_matches = [
        match.player_names
        for match in second_schedule.matches
    ]

    assert first_matches == second_matches


def test_invalid_total_seats_is_rejected() -> None:
    """
    Ten players appearing five times produce fifty seats.

    Fifty is not divisible by four, so the conditions are invalid.
    """
    result = validate_input_conditions(
        player_count=10,
        appearances_per_player=5,
    )

    assert result.is_valid is False
    assert any(
        "divisible by 4" in error
        for error in result.errors
    )


def test_generator_rejects_invalid_total_seats() -> None:
    """The generator should reject mathematically impossible conditions."""
    player_names = [
        f"Player {number}"
        for number in range(1, 11)
    ]

    with pytest.raises(ValueError, match="divisible by 4"):
        generate_schedule(
            player_names=player_names,
            appearances_per_player=5,
        )


def test_duplicate_player_names_are_rejected() -> None:
    """Names should be unique regardless of letter case."""
    player_names = [
        "Alice",
        "Bob",
        "Charlie",
        "alice",
    ]

    with pytest.raises(ValueError, match="unique"):
        generate_schedule(
            player_names=player_names,
            appearances_per_player=1,
        )


def test_export_to_txt(
    valid_schedule,
    tmp_path: Path,
) -> None:
    """TXT export should contain matches and player summaries."""
    output_path = export_to_txt(
        valid_schedule,
        tmp_path / "schedule.txt",
    )

    content = output_path.read_text(encoding="utf-8")

    assert output_path.exists()
    assert "MATCH SCHEDULE" in content
    assert "PLAYER APPEARANCE SUMMARY" in content
    assert "Match 01" in content


def test_export_to_csv(
    valid_schedule,
    tmp_path: Path,
) -> None:
    """CSV export should contain one header and one row per match."""
    output_path = export_to_csv(
        valid_schedule,
        tmp_path / "schedule.csv",
    )

    content = output_path.read_text(encoding="utf-8-sig")
    lines = content.strip().splitlines()

    assert output_path.exists()
    assert len(lines) == valid_schedule.actual_match_count + 1
    assert lines[0].startswith("match_number")


def test_export_to_json(
    valid_schedule,
    tmp_path: Path,
) -> None:
    """JSON export should contain tournament, player, and match data."""
    output_path = export_to_json(
        valid_schedule,
        tmp_path / "schedule.json",
    )

    data = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    assert output_path.exists()
    assert data["tournament"]["player_count"] == 8
    assert data["tournament"]["total_matches"] == 8
    assert len(data["players"]) == 8
    assert len(data["matches"]) == 8
    assert data["validation"]["is_valid"] is True