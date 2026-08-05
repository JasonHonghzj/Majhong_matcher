"""Schedule validation functions."""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Schedule


@dataclass(slots=True)
class ValidationResult:
    """
    Store the result of schedule validation.

    Attributes:
        is_valid:
            True when no validation errors are found.

        errors:
            Problems that make the schedule invalid.

        warnings:
            Non-fatal observations about schedule quality.
    """

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def raise_for_errors(self) -> None:
        """Raise ValueError when the validation result contains errors."""
        if not self.is_valid:
            formatted_errors = "\n".join(
                f"- {error}" for error in self.errors
            )
            raise ValueError(f"Schedule validation failed:\n{formatted_errors}")


def validate_input_conditions(
    player_count: int,
    appearances_per_player: int,
    players_per_match: int = 4,
) -> ValidationResult:
    """
    Validate schedule conditions before generation.

    Args:
        player_count:
            Number of tournament players.

        appearances_per_player:
            Required appearances for every player.

        players_per_match:
            Number of seats in each match.

    Returns:
        A ValidationResult object.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if player_count < players_per_match:
        errors.append(
            f"At least {players_per_match} players are required, "
            f"but only {player_count} were provided."
        )

    if appearances_per_player < 1:
        errors.append("Appearances per player must be at least 1.")

    if players_per_match != 4:
        errors.append("This scheduler currently supports four-player Mahjong only.")

    total_appearances = player_count * appearances_per_player

    if total_appearances % players_per_match != 0:
        errors.append(
            "The total number of player appearances must be divisible by "
            f"{players_per_match}. Received {player_count} players × "
            f"{appearances_per_player} appearances = {total_appearances} seats."
        )

    if player_count == players_per_match and appearances_per_player > 1:
        warnings.append(
            "There are exactly four players, so every match will contain "
            "the same four players."
        )

    return ValidationResult(
        is_valid=not errors,
        errors=errors,
        warnings=warnings,
    )


def validate_schedule(schedule: Schedule) -> ValidationResult:
    """
    Validate a complete generated schedule.

    Args:
        schedule:
            The Schedule object to validate.

    Returns:
        A ValidationResult object.
    """
    errors: list[str] = []
    warnings: list[str] = []

    input_result = validate_input_conditions(
        player_count=len(schedule.players),
        appearances_per_player=schedule.appearances_per_player,
        players_per_match=schedule.players_per_match,
    )

    errors.extend(input_result.errors)
    warnings.extend(input_result.warnings)

    expected_match_count = schedule.expected_match_count

    if schedule.actual_match_count != expected_match_count:
        errors.append(
            f"Expected {expected_match_count} matches, "
            f"but found {schedule.actual_match_count}."
        )

    known_player_ids = {player.player_id for player in schedule.players}
    expected_match_numbers = list(range(1, len(schedule.matches) + 1))
    actual_match_numbers = [match.match_number for match in schedule.matches]

    if actual_match_numbers != expected_match_numbers:
        errors.append(
            "Match numbers must be consecutive and start at 1."
        )

    for match in schedule.matches:
        if len(match.players) != schedule.players_per_match:
            errors.append(
                f"Match {match.match_number} contains {len(match.players)} "
                f"players instead of {schedule.players_per_match}."
            )

        match_player_ids = [player.player_id for player in match.players]

        if len(match_player_ids) != len(set(match_player_ids)):
            errors.append(
                f"Match {match.match_number} contains a duplicate player."
            )

        unknown_ids = set(match_player_ids) - known_player_ids

        if unknown_ids:
            errors.append(
                f"Match {match.match_number} contains unknown player IDs: "
                f"{sorted(unknown_ids)}."
            )

    appearance_counts = schedule.appearance_counts()

    for player in schedule.players:
        actual_appearances = appearance_counts[player.name]

        if actual_appearances != schedule.appearances_per_player:
            errors.append(
                f"{player.name} appears {actual_appearances} times; "
                f"expected {schedule.appearances_per_player}."
            )

    pair_counts = schedule.pair_counts()

    if pair_counts:
        minimum_pair_count = min(pair_counts.values())
        maximum_pair_count = max(pair_counts.values())

        if maximum_pair_count - minimum_pair_count >= 3:
            warnings.append(
                "Pair distribution is uneven: some player pairs meet "
                f"{maximum_pair_count} times while others meet "
                f"{minimum_pair_count} times."
            )

    return ValidationResult(
        is_valid=not errors,
        errors=errors,
        warnings=warnings,
    )