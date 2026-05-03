"""Dungeon master tooling: validation, DM/NPC agents, rules/monster engines, dice, TTS."""

from dungeon_master.config import (
    DATA_DIR,
    DEFAULT_OLLAMA_BASE_URL,
    DEFAULT_OLLAMA_MODEL,
    MONSTERS_DATA_DIR,
    NPC_CORPUS_DIR,
    REPO_ROOT,
    RULES_DATA_DIR,
    SAVES_DIR,
)
from dungeon_master.dice import DiceError, DiceResult, roll, roll_notation
from dungeon_master.validate import validate_dict, validate_paths

__all__ = [
    "DATA_DIR",
    "DEFAULT_OLLAMA_BASE_URL",
    "DEFAULT_OLLAMA_MODEL",
    "DiceError",
    "DiceResult",
    "MONSTERS_DATA_DIR",
    "NPC_CORPUS_DIR",
    "REPO_ROOT",
    "RULES_DATA_DIR",
    "SAVES_DIR",
    "roll",
    "roll_notation",
    "validate_dict",
    "validate_paths",
]
