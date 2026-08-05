"""
Mahjong Match Scheduler.

A Python package for generating randomized Mahjong tournament schedules.
"""

from .generator import ScheduleGenerationError, generate_schedule
from .models import Match, Player, Schedule
from .validator import ValidationResult, validate_schedule

__all__ = [
    "Match",
    "Player",
    "Schedule",
    "ScheduleGenerationError",
    "ValidationResult",
    "generate_schedule",
    "validate_schedule",
]

__version__ = "1.0.0"