from pathlib import Path

from dungeon_master.ingest.routing import RouteResult, infer_game_system_from_path, route_source


def test_infer_5e():
    assert infer_game_system_from_path("foo/DandD 5E/bar.pdf") == "dnd5e"


def test_infer_35():
    assert infer_game_system_from_path("3.5e/PHB.pdf") == "dnd35"


def test_route_monster_manual(tmp_path: Path):
    cfg = {
        "path_rules": [{"contains": "monster manual", "agents": ["monsters", "rules"], "game_system": "dnd5e"}],
        "default": {"agents": ["rules", "dm_lore"], "game_system": None},
    }
    r = route_source("books/Monster Manual.pdf", cfg)
    assert r == RouteResult(agents=("monsters", "rules"), game_system="dnd5e")


def test_route_default_game_from_path(tmp_path: Path):
    cfg = {"path_rules": [], "default": {"agents": ["rules"], "game_system": None}}
    r = route_source("stash/DandD 5E/Phandelver.pdf", cfg)
    assert r.game_system == "dnd5e"
