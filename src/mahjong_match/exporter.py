"""Schedule formatting and export functions."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Schedule
from .validator import validate_schedule


def format_schedule(schedule: Schedule) -> str:
    """
    Convert a schedule into a human-readable text report.

    Args:
        schedule:
            Schedule to format.

    Returns:
        A complete text report.
    """
    validation_result = validate_schedule(schedule)
    appearance_counts = schedule.appearance_counts()
    player_match_numbers = schedule.player_match_numbers()
    pair_counts = schedule.pair_counts()

    lines: list[str] = []

    lines.append("=" * 72)
    lines.append("MAHJONG TOURNAMENT MATCH SCHEDULE")
    lines.append("=" * 72)
    lines.append(f"Number of players       : {len(schedule.players)}")
    lines.append(
        f"Appearances per player  : {schedule.appearances_per_player}"
    )
    lines.append(f"Players per match       : {schedule.players_per_match}")
    lines.append(f"Total matches           : {schedule.actual_match_count}")
    lines.append(f"Random seed             : {schedule.seed}")
    lines.append("")

    lines.append("-" * 72)
    lines.append("MATCH SCHEDULE")
    lines.append("-" * 72)

    for match in schedule.matches:
        player_list = " | ".join(match.player_names)
        lines.append(f"Match {match.match_number:02d}: {player_list}")

    lines.append("")
    lines.append("-" * 72)
    lines.append("PLAYER APPEARANCE SUMMARY")
    lines.append("-" * 72)

    for player in schedule.players:
        match_numbers = player_match_numbers[player.name]
        formatted_match_numbers = ", ".join(
            str(match_number)
            for match_number in match_numbers
        )

        lines.append(
            f"{player.name}: "
            f"{appearance_counts[player.name]} appearances "
            f"(Matches: {formatted_match_numbers})"
        )

    lines.append("")
    lines.append("-" * 72)
    lines.append("PAIRING SUMMARY")
    lines.append("-" * 72)

    if pair_counts:
        sorted_pairs = sorted(
            pair_counts.items(),
            key=lambda item: (-item[1], item[0]),
        )

        for (first_player, second_player), count in sorted_pairs:
            lines.append(
                f"{first_player} + {second_player}: {count} time(s)"
            )
    else:
        lines.append("No pairing information is available.")

    lines.append("")
    lines.append("-" * 72)
    lines.append("VALIDATION")
    lines.append("-" * 72)

    if validation_result.is_valid:
        lines.append("Result: VALID")
    else:
        lines.append("Result: INVALID")

    if validation_result.errors:
        lines.append("Errors:")

        for error in validation_result.errors:
            lines.append(f"  - {error}")

    if validation_result.warnings:
        lines.append("Warnings:")

        for warning in validation_result.warnings:
            lines.append(f"  - {warning}")

    if not validation_result.errors and not validation_result.warnings:
        lines.append("No errors or warnings were found.")

    lines.append("=" * 72)

    return "\n".join(lines)


def export_to_txt(
    schedule: Schedule,
    output_path: str | Path,
) -> Path:
    """
    Export the schedule to a text file.

    Returns:
        The resolved output file path.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        format_schedule(schedule),
        encoding="utf-8",
    )

    return path.resolve()


def export_to_csv(
    schedule: Schedule,
    output_path: str | Path,
) -> Path:
    """
    Export match rows to a CSV file.

    CSV columns:
        match_number, player_1, player_2, player_3, player_4
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        mode="w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.writer(file)

        writer.writerow(
            [
                "match_number",
                "player_1",
                "player_2",
                "player_3",
                "player_4",
            ]
        )

        for match in schedule.matches:
            writer.writerow(
                [
                    match.match_number,
                    *match.player_names,
                ]
            )

    return path.resolve()


def export_to_json(
    schedule: Schedule,
    output_path: str | Path,
) -> Path:
    """
    Export the complete schedule to a JSON file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    appearance_counts = schedule.appearance_counts()
    player_match_numbers = schedule.player_match_numbers()
    validation_result = validate_schedule(schedule)

    data = {
        "tournament": {
            "player_count": len(schedule.players),
            "appearances_per_player": schedule.appearances_per_player,
            "players_per_match": schedule.players_per_match,
            "total_matches": schedule.actual_match_count,
            "seed": schedule.seed,
            "metadata": schedule.metadata,
        },
        "players": [
            {
                "player_id": player.player_id,
                "name": player.name,
                "appearance_count": appearance_counts[player.name],
                "matches": player_match_numbers[player.name],
            }
            for player in schedule.players
        ],
        "matches": [
            {
                "match_number": match.match_number,
                "players": [
                    {
                        "player_id": player.player_id,
                        "name": player.name,
                    }
                    for player in match.players
                ],
            }
            for match in schedule.matches
        ],
        "validation": {
            "is_valid": validation_result.is_valid,
            "errors": validation_result.errors,
            "warnings": validation_result.warnings,
        },
    }

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return path.resolve()


def export_all(
    schedule: Schedule,
    output_directory: str | Path = "output",
    filename_prefix: str = "mahjong_schedule",
) -> dict[str, Path]:
    """
    Export TXT, CSV, and JSON versions of the schedule.

    Returns:
        A dictionary containing the generated paths.
    """
    directory = Path(output_directory)
    directory.mkdir(parents=True, exist_ok=True)

    return {
        "txt": export_to_txt(
            schedule,
            directory / f"{filename_prefix}.txt",
        ),
        "csv": export_to_csv(
            schedule,
            directory / f"{filename_prefix}.csv",
        ),
        "json": export_to_json(
            schedule,
            directory / f"{filename_prefix}.json",
        ),
    }