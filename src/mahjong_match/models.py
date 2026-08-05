"""Data models used by the Mahjong tournament scheduler."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Player:
    """
    Represent one tournament player.

    Attributes:
        player_id:
            A unique integer identifier.

        name:
            The display name of the player.
    """

    player_id: int
    name: str

    def __post_init__(self) -> None:
        cleaned_name = self.name.strip()

        if self.player_id < 1:
            raise ValueError("player_id must be greater than or equal to 1.")

        if not cleaned_name:
            raise ValueError("Player name cannot be empty.")

        object.__setattr__(self, "name", cleaned_name)


@dataclass(frozen=True, slots=True)
class Match:
    """
    Represent one Mahjong match.

    Each match must contain exactly four different players.

    Attributes:
        match_number:
            The one-based match number.

        players:
            A tuple containing exactly four Player objects.
    """

    match_number: int
    players: tuple[Player, Player, Player, Player]

    def __post_init__(self) -> None:
        if self.match_number < 1:
            raise ValueError("match_number must be greater than or equal to 1.")

        if len(self.players) != 4:
            raise ValueError("A Mahjong match must contain exactly four players.")

        player_ids = [player.player_id for player in self.players]

        if len(set(player_ids)) != 4:
            raise ValueError("A player cannot appear twice in the same match.")

    @property
    def player_names(self) -> tuple[str, str, str, str]:
        """Return the four player names in this match."""
        return tuple(player.name for player in self.players)  # type: ignore[return-value]

    @property
    def player_ids(self) -> tuple[int, int, int, int]:
        """Return the four player IDs in this match."""
        return tuple(player.player_id for player in self.players)  # type: ignore[return-value]


@dataclass(slots=True)
class Schedule:
    """
    Represent a complete tournament schedule.

    Attributes:
        players:
            All tournament players.

        matches:
            All generated matches.

        appearances_per_player:
            Required number of appearances for every player.

        players_per_match:
            Number of players in each match. Mahjong uses four.

        seed:
            Optional random seed used during schedule generation.
    """

    players: list[Player]
    matches: list[Match]
    appearances_per_player: int
    players_per_match: int = 4
    seed: int | None = None
    metadata: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if len(self.players) < self.players_per_match:
            raise ValueError(
                f"At least {self.players_per_match} players are required."
            )

        if self.appearances_per_player < 1:
            raise ValueError("appearances_per_player must be at least 1.")

        if self.players_per_match != 4:
            raise ValueError("This project currently supports four-player Mahjong.")

        player_ids = [player.player_id for player in self.players]
        player_names = [player.name.casefold() for player in self.players]

        if len(player_ids) != len(set(player_ids)):
            raise ValueError("Player IDs must be unique.")

        if len(player_names) != len(set(player_names)):
            raise ValueError("Player names must be unique.")

    @property
    def total_player_appearances(self) -> int:
        """Return the required total number of player seats."""
        return len(self.players) * self.appearances_per_player

    @property
    def expected_match_count(self) -> int:
        """Return the mathematically required number of matches."""
        return self.total_player_appearances // self.players_per_match

    @property
    def actual_match_count(self) -> int:
        """Return the number of generated matches."""
        return len(self.matches)

    def appearance_counts(self) -> dict[str, int]:
        """
        Count how many matches each player attends.

        Returns:
            A dictionary using player names as keys.
        """
        counts = {player.name: 0 for player in self.players}

        for match in self.matches:
            for player in match.players:
                counts[player.name] += 1

        return counts

    def player_match_numbers(self) -> dict[str, list[int]]:
        """
        Return the match numbers attended by each player.

        Example:
            {
                "Player 1": [1, 3, 5],
                "Player 2": [1, 2, 4],
            }
        """
        result = {player.name: [] for player in self.players}

        for match in self.matches:
            for player in match.players:
                result[player.name].append(match.match_number)

        return result

    def pair_counts(self) -> dict[tuple[str, str], int]:
        """
        Count how many times each pair of players appears together.

        Returns:
            A dictionary in which keys are alphabetically ordered name pairs.
        """
        counts: dict[tuple[str, str], int] = {}

        for match in self.matches:
            match_players = list(match.players)

            for first_index in range(len(match_players)):
                for second_index in range(first_index + 1, len(match_players)):
                    first_name = match_players[first_index].name
                    second_name = match_players[second_index].name
                    pair = tuple(sorted((first_name, second_name)))

                    counts[pair] = counts.get(pair, 0) + 1

        return counts

    def get_player(self, player_name: str) -> Player | None:
        """Find a player by name, ignoring letter case."""
        normalized_name = player_name.strip().casefold()

        for player in self.players:
            if player.name.casefold() == normalized_name:
                return player

        return None

    @classmethod
    def from_player_names(
        cls,
        player_names: Iterable[str],
        appearances_per_player: int,
        seed: int | None = None,
    ) -> Schedule:
        """
        Create an empty schedule from a collection of player names.

        Match generation is performed separately by generator.py.
        """
        players = [
            Player(player_id=index, name=name)
            for index, name in enumerate(player_names, start=1)
        ]

        return cls(
            players=players,
            matches=[],
            appearances_per_player=appearances_per_player,
            seed=seed,
        )
