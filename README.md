# Mahjong Tournament Match Scheduler

A command-line and desktop application for creating balanced four-player Mahjong tournament schedules.

Built with the hope of one day organizing Mahjong tournaments myself. I wanted a tool that could generate fair match schedules for a group of friends during playtesting, so I decided to build one.

## Table of Contents

1. [Overview](#overview)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [How to Use](#how-to-use)
5. [Input Requirements](#input-requirements)
6. [Output Files](#output-files)
7. [How It Works](#how-it-works)
8. [Python API](#python-api)
9. [Deployment and Distribution](#deployment-and-distribution)
10. [Project Structure](#project-structure)
11. [Development](#development)
12. [Current Limitations](#current-limitations)
13. [License](#license)

## Overview

The scheduler accepts a list of unique players and the number of matches each
player should attend. It generates and validates a complete tournament
schedule. Results can be viewed in a terminal or desktop window and exported
as TXT, CSV, and JSON files.

### Main Features

- Seats exactly four distinct players in every match.
- Gives every player the requested number of appearances.
- Calculates the required match count as:

  ```text
  number of players * appearances per player / 4
  ```

- Uses randomized scoring to reduce repeated pairings and consecutive
  appearances.
- Tries multiple candidate schedules and keeps the lowest-scoring valid result.
- Supports deterministic generation with a random seed.
- Reports each player's match numbers and the frequency of every pairing.
- Validates the generated schedule before returning or exporting it.

This is a heuristic scheduler, not an optimizer. It seeks a balanced schedule
but does not guarantee the mathematical optimum or prohibit repeated
four-player groups.

## Requirements

### Runtime Requirements

- Python 3.11 or newer
- Tkinter for the GUI (included with most standard Python installations)

The scheduler uses only the Python standard library at runtime.

### Development Requirements

Development tools are listed in `requirement.txt` and in the `dev` optional
dependency group in `pyproject.toml`:

- pytest
- pytest-cov
- Ruff

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/JasonHonghzj/Mahjong-tournament-match.git
cd "Mahjong tournament match"
```

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Development Dependencies

```bash
python -m pip install -r requirement.txt
```

### 4. Add the Source Directory to Python

Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
```

macOS or Linux:

```bash
export PYTHONPATH=src
```

Setting `PYTHONPATH` allows the package to run directly from the repository's
`src` layout.

## How to Use

Use either the command-line interface or the Tkinter graphical interface.

### Command-Line Interface

#### Interactive Mode

If player names or appearances are omitted, the CLI prompts for them:

```bash
python -m mahjong_match.cli
```

#### Direct Command

Windows PowerShell:

```powershell
python -m mahjong_match.cli `
  --players Alice Bob Charlie David Emma Frank Grace Henry `
  --appearances 4 `
  --seed 2026
```

macOS or Linux:

```bash
python -m mahjong_match.cli \
  --players Alice Bob Charlie David Emma Frank Grace Henry \
  --appearances 4 \
  --seed 2026
```

Names containing spaces must be quoted, for example `"Alice Chen"`.

#### CLI Options

| Option | Description |
| --- | --- |
| `--players NAME [NAME ...]` | Unique player names. Prompts if omitted. |
| `--appearances INTEGER` | Required appearances per player. Prompts if omitted. |
| `--seed INTEGER` | Optional seed for reproducible output. |
| `--max-attempts INTEGER` | Candidate schedules to try; default is `2000`. |
| `--output-directory PATH` | Export directory; default is `output`. |
| `--filename-prefix TEXT` | Export filename prefix; default is `mahjong_schedule`. |
| `--no-export` | Print the report without writing files. |
| `--gui` | Open the graphical interface instead of running the CLI. |

See the built-in help:

```bash
python -m mahjong_match.cli --help
```

### Graphical Interface

Start the Tkinter GUI with either command:

```bash
python -m mahjong_match.gui
```

```bash
python -m mahjong_match.cli --gui
```

The GUI lets you:

- Create fields for 4 to 100 players.
- Edit every player name.
- Set appearances per player and an optional random seed.
- Generate and review the complete text report.
- Choose a directory and export TXT, CSV, and JSON files.

If the seed field is blank, the GUI generates a seed and displays it after the
schedule is created.

## Input Requirements

A request must satisfy all of the following:

- At least four players are required.
- Names cannot be blank.
- Names must be unique, ignoring letter case.
- Appearances per player must be at least one.
- The total number of seats must be divisible by four.

For example, eight players with four appearances each require:

```text
8 * 4 = 32 player seats
32 / 4 = 8 matches
```

Ten players with five appearances each are invalid because 50 is not divisible
by four.

Valid input conditions do not guarantee that the heuristic will find a
schedule within the configured attempt limit. If generation fails, increase
`--max-attempts` or adjust the tournament conditions.

## Output Files

Unless `--no-export` is used, the CLI creates three files:

```text
output/
|-- mahjong_schedule.txt
|-- mahjong_schedule.csv
`-- mahjong_schedule.json
```

- **TXT** contains tournament settings, matches, player appearance summaries,
  pairing counts, and validation results.
- **CSV** contains one row per match with the columns `match_number`,
  `player_1`, `player_2`, `player_3`, and `player_4`.
- **JSON** contains tournament metadata, player IDs and appearances, matches,
  and validation errors or warnings.

Use `--output-directory` and `--filename-prefix` to customize the paths:

```bash
python -m mahjong_match.cli \
  --players A B C D E F G H \
  --appearances 4 \
  --output-directory results \
  --filename-prefix round_robin
```

## How It Works

For each generation attempt, the scheduler:

1. Tracks how many appearances every player still needs.
2. Builds each match from eligible four-player combinations.
3. Rejects choices that would make remaining appearance requirements
   impossible.
4. Scores choices using repeated-pair penalties, consecutive-match penalties,
   remaining-appearance urgency, and a randomized tie-breaker.
5. Selects from a small pool of the best choices.
6. Scores completed schedules using pairing variance, maximum pair frequency,
   and consecutive appearances.
7. Keeps the best candidate found across all attempts.
8. Validates the final schedule.

The default candidate pool size is five. It can be changed through the Python
API, while the CLI exposes the number of attempts.

## Python API

```python
from mahjong_match import generate_schedule, validate_schedule
from mahjong_match.exporter import export_all, format_schedule

players = [
    "Alice",
    "Bob",
    "Charlie",
    "David",
    "Emma",
    "Frank",
    "Grace",
    "Henry",
]

schedule = generate_schedule(
    player_names=players,
    appearances_per_player=4,
    seed=2026,
    max_attempts=2_000,
    candidate_pool_size=5,
)

result = validate_schedule(schedule)
print(format_schedule(schedule))

if result.is_valid:
    export_all(schedule, output_directory="output")
```

The public package also exports `Player`, `Match`, `Schedule`,
`ScheduleGenerationError`, and `ValidationResult`.

## Deployment and Distribution

This is a local Python application. It does not require a web server, database,
container, or cloud platform.

### Run on Another Computer

1. Install Python 3.11 or newer.
2. Clone or copy the repository.
3. Create and activate a virtual environment.
4. Install the dependencies from `requirement.txt`.
5. Set `PYTHONPATH` to `src`.
6. Start the CLI or GUI using the commands in
   [How to Use](#how-to-use).

### Package Distribution

`pyproject.toml` contains package metadata and defines the `mahjong-match` and
`mahjong-match-gui` console commands. Install the project before using those
commands:

```bash
python -m pip install .
mahjong-match --help
```

## Project Structure

```text
Mahjong tournament match/
|-- src/mahjong_match/
|   |-- __init__.py       # Public package API
|   |-- cli.py            # CLI and interactive prompts
|   |-- exporter.py       # Text formatting and TXT/CSV/JSON export
|   |-- generator.py      # Randomized balanced scheduling heuristic
|   |-- gui.py            # Tkinter desktop application
|   |-- models.py         # Player, Match, and Schedule data models
|   `-- validator.py      # Input and completed-schedule validation
|-- tests/
|   `-- test_schedule.py  # Generation, validation, seed, and export tests
|-- examples/
|   `-- sample_output.txt
|-- output/               # Default generated-file directory
|-- Mahjong_gamer_random_matching.py
|-- pyproject.toml
|-- requirement.txt
`-- README.md
```

`Mahjong_gamer_random_matching.py` is the original standalone eight-player
prototype. The configurable application is implemented in `src/mahjong_match`.

## Development

### Run Tests

Run the test suite:

```bash
python -m pytest
```

### Run Lint Checks

Run lint checks:

```bash
python -m ruff check .
```

### Check Formatting

Run the formatter check:

```bash
python -m ruff format --check .
```

## Current Limitations

- Only four-player Mahjong is supported.
- Every player must have the same number of appearances.
- Schedule quality is heuristic and depends on the seed and attempt count.
- Pairing-balance warnings consider pairs that occur in the schedule; pairs
  that never meet are not included in that warning calculation.
- The GUI caps the player count at 100, but large tournaments may be slow
  because candidate four-player combinations grow rapidly.

## License

This project is available under the MIT License. See `LICENSE` for details.
