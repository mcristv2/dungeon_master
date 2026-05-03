"""Web UI session persistence."""

from __future__ import annotations

import json

import pytest

from dungeon_master.web import session_store


@pytest.fixture
def isolated_session(tmp_path, monkeypatch):
    monkeypatch.setattr(session_store, "SAVES_DIR", tmp_path)
    monkeypatch.setattr(session_store, "SESSION_FILE", tmp_path / "web_session.json")
    monkeypatch.setattr(session_store, "DATA_DIR", tmp_path / "data")
    (tmp_path / "web_session.json").unlink(missing_ok=True)
    yield


def test_load_creates_default(isolated_session):
    s = session_store.load_session()
    assert s["version"] >= 1
    assert "dm" in s and "catalog" in s
    assert session_store.SESSION_FILE.is_file()


def test_save_roundtrip(isolated_session):
    s = session_store.load_session()
    s["party"] = [
        {
            "character_id": "pc_test",
            "name": "Tester",
            "sheet": {
                "game_system": "adnd2e",
                "summary": "unit test",
                "inventory": [],
                "conditions": [],
                "extensions": {"wallet": {"gp": 50, "credits": 0}},
            },
        }
    ]
    session_store.save_session(s)
    raw = json.loads(session_store.SESSION_FILE.read_text(encoding="utf-8"))
    assert raw["party"][0]["name"] == "Tester"


def test_list_worldbook_roots_empty(isolated_session):
    out = session_store.list_worldbook_roots("nonexistent_system")
    assert out == {"dm_lore": [], "rules": []}
