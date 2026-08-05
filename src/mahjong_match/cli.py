"""Command-line interface for the Mahjong match scheduler."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .exporter import export_all, format_schedule
from .generator import ScheduleGenerationError, generate_schedule


def _positive_integer(value: str) -> int:
    """Parse and validate a positive integer argument."""
    try:
        integer_value = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"{value!r} is not an integer."
        ) from error

    if integer_value < 1:
        raise argparse.ArgumentTypeError(
            "The value must be greater than or equal to 1."
        )

    return integer_value


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="mahjong-match",
        description=(
            "Generate a randomized and balanced four-player "
            "Mahjong tournament schedule."
        ),
    )

    parser.add_argument(
        "--players",
        nargs="+",
        help=(
            "Player names separated by spaces. "
            "Use quotation marks around names containing spaces."
        ),
    )

    parser.add_argument(
        "--appearances",
        type=_positive_integer,
        help="Required number of appearances for each player.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible generation.",
    )

    parser.add_argument(
        "--max-attempts",
        type=_positive_integer,
        default=2_000,
        help="Maximum generation attempts. Default: 2000.",
    )

    parser.add_argument(
        "--output-directory",
        type=Path,
        default=Path("output"),
        help="Directory used for exported files. Default: output",
    )

    parser.add_argument(
        "--filename-prefix",
        default="mahjong_schedule",
        help="Prefix used for exported files.",
    )

    parser.add_argument(
        "--no-export",
        action="store_true",
        help="Print the schedule without creating output files.",
    )

    parser.add_argument(
        "--gui",
        action="store_true",
        help="Open the graphical interface.",
    )

    return parser


def _prompt_player_names() -> list[str]:
    """Read player names interactively."""
    while True:
        raw_player_count = input(
            "Enter the number of players: "
        ).strip()

        try:
            player_count = int(raw_player_count)
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if player_count < 4:
            print("At least four players are required.")
            continue

        break

    player_names: list[str] = []

    print(
        "\nEnter one name for each player. "
        "Names must be unique.\n"
    )

    for player_number in range(1, player_count + 1):
        while True:
            player_name = input(
                f"Player {player_number} name: "
            ).strip()

            if not player_name:
                print("Player name cannot be empty.")
                continue

            if player_name.casefold() in {
                name.casefold()
                for name in player_names
            }:
                print("Player names must be unique.")
                continue

            player_names.append(player_name)
            break

    return player_names


def _prompt_appearances() -> int:
    """Read appearances per player interactively."""
    while True:
        raw_value = input(
            "\nEnter appearances per player: "
        ).strip()

        try:
            appearances = int(raw_value)
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if appearances < 1:
            print("Appearances must be at least 1.")
            continue

        return appearances


def run_cli(args: argparse.Namespace) -> int:
    """
    Generate and optionally export a schedule.

    Returns:
        Process exit code.
    """
    player_names = args.players or _prompt_player_names()
    appearances = args.appearances

    if appearances is None:
        appearances = _prompt_appearances()

    total_seats = len(player_names) * appearances

    print()
    print(f"Total player seats: {total_seats}")
    print("Required seats per match: 4")

    if total_seats % 4 != 0:
        print(
            "\nError: the total number of player seats "
            "must be divisible by 4."
        )
        print(
            f"{len(player_names)} players × "
            f"{appearances} appearances = {total_seats} seats."
        )
        return 1

    print(f"Calculated match count: {total_seats // 4}")
    print("\nGenerating schedule...\n")

    try:
        schedule = generate_schedule(
            player_names=player_names,
            appearances_per_player=appearances,
            seed=args.seed,
            max_attempts=args.max_attempts,
        )
    except (ValueError, ScheduleGenerationError) as error:
        print(f"Unable to generate schedule: {error}", file=sys.stderr)
        return 1

    print(format_schedule(schedule))

    if not args.no_export:
        exported_files = export_all(
            schedule=schedule,
            output_directory=args.output_directory,
            filename_prefix=args.filename_prefix,
        )

        print("\nExported files:")

        for file_type, file_path in exported_files.items():
            print(f"  {file_type.upper()}: {file_path}")

    return 0


def main() -> None:
    """Application entry point."""
    parser = build_parser()
    args = parser.parse_args()

    if args.gui:
        from .gui import main as gui_main

        gui_main()
        return

    exit_code = run_cli(args)
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
