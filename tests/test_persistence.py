"""NPC / monster save and load."""

from __future__ import annotations

from pathlib import Path

import pytest

from dungeon_master.persistence import (
    load_monster,
    load_npc,
    list_saved_monsters,
    list_saved_npcs,
    save_monster,
    save_npc,
)


def test_save_roundtrip_npc(tmp_path: Path):
    rec = {
        "npc_id": "test_goblin",
        "name": "Snik",
        "status": "active",
        "sheet": {"game_system": "adnd2e", "summary": "goblin", "extensions": {}},
    }
    save_npc(rec, tmp_path)
    assert "test_goblin" in list_saved_npcs(tmp_path)
    got = load_npc("test_goblin", tmp_path)
    assert got["name"] == "Snik"


def test_save_roundtrip_monster(tmp_path: Path):
    rec = {
        "monster_id": "m1",
        "name": "Blob",
        "game_system": "adnd2e",
        "statistics": {"hp": 10},
    }
    save_monster(rec, tmp_path)
    assert "m1" in list_saved_monsters(tmp_path)
    assert load_monster("m1", tmp_path)["name"] == "Blob"


def test_load_missing(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_npc("nope", tmp_path)
