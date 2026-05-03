"""Paths and defaults for dungeon_master."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_OLLAMA_BASE_URL = os.environ.get(
    "OLLAMA_BASE_URL",
    "http://steambox:11434",
).rstrip("/")

DEFAULT_OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")

DATA_DIR = Path(os.environ.get("DM_DATA_DIR", str(REPO_ROOT / "data")))
ORIGINALS_DIR = DATA_DIR / "originals"
DERIVED_DATA_DIR = DATA_DIR / "derived"
RULES_DATA_DIR = DATA_DIR / "rules"
MONSTERS_DATA_DIR = DATA_DIR / "monsters"
NPC_CORPUS_DIR = DATA_DIR / "npcs" / "corpus"
DM_LORE_DIR = DATA_DIR / "dm_lore"
SAVES_DIR = Path(os.environ.get("DM_SAVES_DIR", str(REPO_ROOT / "saves")))
DEFAULT_ROUTING_CONFIG = REPO_ROOT / "data" / "ingest_routing.yaml"
