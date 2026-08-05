"""Randomized Mahjong tournament schedule generator."""

from __future__ import annotations

import itertools
import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .models import Match, Player, Schedule
from .validator import validate_input_conditions, validate_schedule


class ScheduleGenerationError(RuntimeError):
    """Raised when a valid schedule cannot be generated."""


@dataclass(slots=True)
class _CandidateSchedule:
    """Internal representation of one generated candidate."""

    matches: list[tuple[int, ...]]
    score: float


def _normalize_player_names(player_names: Sequence[str]) -> list[str]:
    """
    Clean and validate player names.

    Args:
        player_names:
            Raw names supplied by the user.

    Returns:
        Cleaned player names.

    Raises:
        ValueError:
            If names are empty or duplicated.
    """
    cleaned_names = [name.strip() for name in player_names]

    if any(not name for name in cleaned_names):
        raise ValueError("Player names cannot be empty.")

    normalized_names = [name.casefold() for name in cleaned_names]

    if len(normalized_names) != len(set(normalized_names)):
        raise ValueError("Player names must be unique.")

    return cleaned_names


def _candidate_group_score(
    group: tuple[int, ...],
    remaining: list[int],
    pair_counts: Counter[tuple[int, int]],
    previous_match: set[int],
    random_source: random.Random,
) -> float:
    """
    Calculate a score for one possible group.

    Lower scores are preferred.
    """
    pair_repeat_penalty = 0.0

    for first_player, second_player in itertools.combinations(group, 2):
        pair = tuple(sorted((first_player, second_player)))
        existing_count = pair_counts[pair]

        pair_repeat_penalty += existing_count * existing_count * 6.0

    consecutive_player_count = len(set(group) & previous_match)
    consecutive_penalty = consecutive_player_count * 1.75

    remaining_values = [remaining[player_id] for player_id in group]
    urgency_reward = sum(remaining_values) * -1.25

    remaining_spread = max(remaining_values) - min(remaining_values)
    remaining_balance_penalty = remaining_spread * 0.5

    random_tie_breaker = random_source.random() * 0.1

    return (
        pair_repeat_penalty
        + consecutive_penalty
        + urgency_reward
        + remaining_balance_penalty
        + random_tie_breaker
    )


def _final_schedule_score(
    matches: list[tuple[int, ...]],
    player_count: int,
) -> float:
    """
    Evaluate the overall quality of a candidate schedule.

    Lower scores represent more balanced schedules.
    """
    pair_counts: Counter[tuple[int, int]] = Counter()
    consecutive_penalty = 0.0

    previous_match: set[int] = set()

    for match in matches:
        current_match = set(match)

        consecutive_penalty += len(current_match & previous_match) * 0.75

        for first_player, second_player in itertools.combinations(match, 2):
            pair = tuple(sorted((first_player, second_player)))
            pair_counts[pair] += 1

        previous_match = current_match

    all_pair_counts = [
        pair_counts[(first_player, second_player)]
        for first_player in range(player_count)
        for second_player in range(first_player + 1, player_count)
    ]

    if all_pair_counts:
        mean_pair_count = sum(all_pair_counts) / len(all_pair_counts)

        pair_variance = sum(
            (count - mean_pair_count) ** 2
            for count in all_pair_counts
        ) / len(all_pair_counts)

        maximum_pair_count = max(all_pair_counts)
    else:
        pair_variance = 0.0
        maximum_pair_count = 0

    return (
        pair_variance * 20.0
        + maximum_pair_count * 2.0
        + consecutive_penalty
    )


def _build_candidate(
    player_count: int,
    appearances_per_player: int,
    random_source: random.Random,
    candidate_pool_size: int,
) -> _CandidateSchedule | None:
    """
    Attempt to build one complete candidate schedule.

    Returns:
        A candidate schedule, or None when the attempt reaches a dead end.
    """
    players_per_match = 4
    total_matches = (
        player_count * appearances_per_player
    ) // players_per_match

    remaining = [appearances_per_player] * player_count
    pair_counts: Counter[tuple[int, int]] = Counter()
    matches: list[tuple[int, ...]] = []
    previous_match: set[int] = set()

    for match_index in range(total_matches):
        eligible_players = [
            player_id
            for player_id, remaining_count in enumerate(remaining)
            if remaining_count > 0
        ]

        if len(eligible_players) < players_per_match:
            return None

        combinations = list(
            itertools.combinations(eligible_players, players_per_match)
        )

        random_source.shuffle(combinations)

        scored_groups: list[tuple[float, tuple[int, ...]]] = []

        for group in combinations:
            slots_after_match = sum(remaining) - players_per_match
            players_still_required = sum(
                1
                for player_id in eligible_players
                if remaining[player_id] - (1 if player_id in group else 0) > 0
            )

            matches_left = total_matches - match_index - 1
            available_future_slots = matches_left * players_per_match

            if players_still_required > 0 and slots_after_match == 0:
                continue

            if slots_after_match != available_future_slots:
                continue

            impossible_player = False

            for player_id in eligible_players:
                future_remaining = remaining[player_id]

                if player_id in group:
                    future_remaining -= 1

                if future_remaining > matches_left:
                    impossible_player = True
                    break

            if impossible_player:
                continue

            score = _candidate_group_score(
                group=group,
                remaining=remaining,
                pair_counts=pair_counts,
                previous_match=previous_match,
                random_source=random_source,
            )

            scored_groups.append((score, group))

        if not scored_groups:
            return None

        scored_groups.sort(key=lambda item: item[0])

        pool_limit = min(candidate_pool_size, len(scored_groups))
        selected_pool = scored_groups[:pool_limit]

        weights = [
            pool_limit - index
            for index in range(pool_limit)
        ]

        _, selected_group = random_source.choices(
            selected_pool,
            weights=weights,
            k=1,
        )[0]

        matches.append(selected_group)

        for player_id in selected_group:
            remaining[player_id] -= 1

        for first_player, second_player in itertools.combinations(
            selected_group,
            2,
        ):
            pair = tuple(sorted((first_player, second_player)))
            pair_counts[pair] += 1

        previous_match = set(selected_group)

    if any(remaining_count != 0 for remaining_count in remaining):
        return None

    return _CandidateSchedule(
        matches=matches,
        score=_final_schedule_score(matches, player_count),
    )


def generate_schedule(
    player_names: Sequence[str],
    appearances_per_player: int,
    *,
    seed: int | None = None,
    max_attempts: int = 2_000,
    candidate_pool_size: int = 5,
) -> Schedule:
    """
    Generate a randomized four-player Mahjong tournament schedule.

    Args:
        player_names:
            A sequence containing all player names.

        appearances_per_player:
            Required number of matches for every player.

        seed:
            Optional random seed. Providing the same seed and settings usually
            produces the same schedule.

        max_attempts:
            Maximum number of candidate schedules to try.

        candidate_pool_size:
            Number of high-scoring groups considered at each selection step.

    Returns:
        A valid Schedule object.

    Raises:
        ValueError:
            If input conditions are invalid.

        ScheduleGenerationError:
            If no valid schedule is found within max_attempts.
    """
    cleaned_names = _normalize_player_names(player_names)

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")

    if candidate_pool_size < 1:
        raise ValueError("candidate_pool_size must be at least 1.")

    input_validation = validate_input_conditions(
        player_count=len(cleaned_names),
        appearances_per_player=appearances_per_player,
        players_per_match=4,
    )

    input_validation.raise_for_errors()

    players = [
        Player(player_id=index, name=name)
        for index, name in enumerate(cleaned_names, start=1)
    ]

    master_random = random.Random(seed)
    best_candidate: _CandidateSchedule | None = None

    for _ in range(max_attempts):
        attempt_seed = master_random.randrange(0, 2**63)
        attempt_random = random.Random(attempt_seed)

        candidate = _build_candidate(
            player_count=len(players),
            appearances_per_player=appearances_per_player,
            random_source=attempt_random,
            candidate_pool_size=candidate_pool_size,
        )

        if candidate is None:
            continue

        if best_candidate is None or candidate.score < best_candidate.score:
            best_candidate = candidate

            if candidate.score == 0:
                break

    if best_candidate is None:
        raise ScheduleGenerationError(
            "Unable to generate a valid schedule with the supplied conditions. "
            "Try changing the number of appearances or increasing max_attempts."
        )

    matches: list[Match] = []

    for match_number, player_indexes in enumerate(
        best_candidate.matches,
        start=1,
    ):
        match_players = tuple(
            players[player_index]
            for player_index in player_indexes
        )

        matches.append(
            Match(
                match_number=match_number,
                players=match_players,  # type: ignore[arg-type]
            )
        )

    schedule = Schedule(
        players=players,
        matches=matches,
        appearances_per_player=appearances_per_player,
        players_per_match=4,
        seed=seed,
        metadata={
            "generator": "randomized balanced scheduler",
            "generation_score": f"{best_candidate.score:.4f}",
        },
    )

    validation_result = validate_schedule(schedule)

    if not validation_result.is_valid:
        raise ScheduleGenerationError(
            "The generated schedule failed validation:\n"
            + "\n".join(validation_result.errors)
        )

    return schedule
