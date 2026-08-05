"""Tkinter graphical interface for the Mahjong match scheduler."""

from __future__ import annotations

import random
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from .exporter import export_all, format_schedule
from .generator import ScheduleGenerationError, generate_schedule
from .models import Schedule


class MahjongSchedulerApp:
    """Main Tkinter application."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Mahjong Tournament Match Scheduler")
        self.root.geometry("940x720")
        self.root.minsize(760, 560)

        self.current_schedule: Schedule | None = None

        self.player_count_variable = tk.StringVar(value="8")
        self.appearances_variable = tk.StringVar(value="4")
        self.seed_variable = tk.StringVar(value="")
        self.status_variable = tk.StringVar(
            value="Enter the tournament conditions."
        )

        self._build_interface()
        self._create_default_player_names()

    def _build_interface(self) -> None:
        """Build all interface widgets."""
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        settings_frame = ttk.LabelFrame(
            main_frame,
            text="Tournament settings",
            padding=10,
        )
        settings_frame.pack(fill=tk.X)

        ttk.Label(
            settings_frame,
            text="Number of players:",
        ).grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)

        player_count_entry = ttk.Entry(
            settings_frame,
            textvariable=self.player_count_variable,
            width=10,
        )
        player_count_entry.grid(
            row=0,
            column=1,
            sticky=tk.W,
            padx=5,
            pady=5,
        )

        ttk.Button(
            settings_frame,
            text="Create player fields",
            command=self._create_player_fields,
        ).grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(
            settings_frame,
            text="Appearances per player:",
        ).grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)

        ttk.Entry(
            settings_frame,
            textvariable=self.appearances_variable,
            width=10,
        ).grid(row=0, column=4, sticky=tk.W, padx=5, pady=5)

        ttk.Label(
            settings_frame,
            text="Random seed:",
        ).grid(row=0, column=5, sticky=tk.W, padx=5, pady=5)

        ttk.Entry(
            settings_frame,
            textvariable=self.seed_variable,
            width=14,
        ).grid(row=0, column=6, sticky=tk.W, padx=5, pady=5)

        names_frame = ttk.LabelFrame(
            main_frame,
            text="Player names",
            padding=10,
        )
        names_frame.pack(fill=tk.X, pady=(10, 0))

        self.names_container = ttk.Frame(names_frame)
        self.names_container.pack(fill=tk.X)

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)

        ttk.Button(
            button_frame,
            text="Generate schedule",
            command=self._generate_schedule,
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            button_frame,
            text="Export TXT, CSV and JSON",
            command=self._export_schedule,
        ).pack(side=tk.LEFT, padx=8)

        ttk.Button(
            button_frame,
            text="Clear output",
            command=self._clear_output,
        ).pack(side=tk.LEFT, padx=8)

        result_frame = ttk.LabelFrame(
            main_frame,
            text="Generated schedule",
            padding=10,
        )
        result_frame.pack(fill=tk.BOTH, expand=True)

        self.output_text = scrolledtext.ScrolledText(
            result_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
        )
        self.output_text.pack(fill=tk.BOTH, expand=True)

        status_label = ttk.Label(
            main_frame,
            textvariable=self.status_variable,
            anchor=tk.W,
        )
        status_label.pack(fill=tk.X, pady=(8, 0))

        self.player_name_variables: list[tk.StringVar] = []

    def _parse_player_count(self) -> int:
        """Read and validate the player count."""
        try:
            player_count = int(self.player_count_variable.get())
        except ValueError as error:
            raise ValueError(
                "Number of players must be a whole number."
            ) from error

        if player_count < 4:
            raise ValueError("At least four players are required.")

        if player_count > 100:
            raise ValueError(
                "The GUI supports a maximum of 100 players."
            )

        return player_count

    def _create_default_player_names(self) -> None:
        """Create the initial name fields."""
        self._create_player_fields()

    def _create_player_fields(self) -> None:
        """Create one Entry widget for each player."""
        try:
            player_count = self._parse_player_count()
        except ValueError as error:
            messagebox.showerror("Invalid player count", str(error))
            return

        previous_names = [
            variable.get()
            for variable in self.player_name_variables
        ]

        for child in self.names_container.winfo_children():
            child.destroy()

        self.player_name_variables.clear()

        columns = 4

        for player_index in range(player_count):
            default_name = (
                previous_names[player_index]
                if player_index < len(previous_names)
                else f"Player {player_index + 1}"
            )

            variable = tk.StringVar(value=default_name)
            self.player_name_variables.append(variable)

            row = player_index // columns
            column_group = (player_index % columns) * 2

            ttk.Label(
                self.names_container,
                text=f"{player_index + 1}:",
            ).grid(
                row=row,
                column=column_group,
                sticky=tk.E,
                padx=(4, 2),
                pady=3,
            )

            ttk.Entry(
                self.names_container,
                textvariable=variable,
                width=17,
            ).grid(
                row=row,
                column=column_group + 1,
                sticky=tk.W,
                padx=(0, 8),
                pady=3,
            )

        self.status_variable.set(
            f"Created {player_count} player fields."
        )

    def _read_appearances(self) -> int:
        """Read and validate appearances per player."""
        try:
            appearances = int(self.appearances_variable.get())
        except ValueError as error:
            raise ValueError(
                "Appearances per player must be a whole number."
            ) from error

        if appearances < 1:
            raise ValueError(
                "Appearances per player must be at least 1."
            )

        return appearances

    def _read_seed(self) -> int | None:
        """Read the optional random seed."""
        raw_seed = self.seed_variable.get().strip()

        if not raw_seed:
            return random.randrange(0, 2**31)

        try:
            return int(raw_seed)
        except ValueError as error:
            raise ValueError(
                "Random seed must be a whole number."
            ) from error

    def _read_player_names(self) -> list[str]:
        """Read all player names from the GUI."""
        names = [
            variable.get().strip()
            for variable in self.player_name_variables
        ]

        if any(not name for name in names):
            raise ValueError("Player names cannot be empty.")

        normalized_names = [name.casefold() for name in names]

        if len(normalized_names) != len(set(normalized_names)):
            raise ValueError("Player names must be unique.")

        return names

    def _generate_schedule(self) -> None:
        """Generate and display a schedule."""
        try:
            expected_player_count = self._parse_player_count()

            if expected_player_count != len(
                self.player_name_variables
            ):
                raise ValueError(
                    "The number of player fields does not match the "
                    "player count. Click 'Create player fields' first."
                )

            player_names = self._read_player_names()
            appearances = self._read_appearances()
            seed = self._read_seed()

            total_seats = len(player_names) * appearances

            if total_seats % 4 != 0:
                raise ValueError(
                    f"{len(player_names)} players × "
                    f"{appearances} appearances = {total_seats} seats. "
                    "The total must be divisible by 4."
                )

            self.status_variable.set("Generating schedule...")
            self.root.update_idletasks()

            schedule = generate_schedule(
                player_names=player_names,
                appearances_per_player=appearances,
                seed=seed,
                max_attempts=2_000,
            )

        except (ValueError, ScheduleGenerationError) as error:
            self.current_schedule = None
            self.status_variable.set("Schedule generation failed.")
            messagebox.showerror(
                "Unable to generate schedule",
                str(error),
            )
            return

        self.current_schedule = schedule

        self.output_text.delete("1.0", tk.END)
        self.output_text.insert(
            tk.END,
            format_schedule(schedule),
        )
        self.output_text.see("1.0")

        self.seed_variable.set(str(seed))
        self.status_variable.set(
            f"Generated {schedule.actual_match_count} matches successfully."
        )

    def _export_schedule(self) -> None:
        """Export the current schedule."""
        if self.current_schedule is None:
            messagebox.showwarning(
                "No schedule",
                "Generate a schedule before exporting.",
            )
            return

        selected_directory = filedialog.askdirectory(
            title="Select output directory",
            initialdir=str(Path.cwd()),
        )

        if not selected_directory:
            return

        try:
            exported_files = export_all(
                schedule=self.current_schedule,
                output_directory=selected_directory,
            )
        except OSError as error:
            messagebox.showerror(
                "Export failed",
                str(error),
            )
            return

        file_list = "\n".join(
            f"{file_type.upper()}: {path}"
            for file_type, path in exported_files.items()
        )

        self.status_variable.set("Schedule exported successfully.")

        messagebox.showinfo(
            "Export complete",
            f"Generated files:\n\n{file_list}",
        )

    def _clear_output(self) -> None:
        """Clear the displayed output."""
        self.output_text.delete("1.0", tk.END)
        self.current_schedule = None
        self.status_variable.set("Output cleared.")


def main() -> None:
    """Start the graphical application."""
    root = tk.Tk()
    MahjongSchedulerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()