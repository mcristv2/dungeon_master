"""Monster engine with stub LLM."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.monster_engine import MonsterEngine


class _FakeOllama:
    model = "fake"

    def chat(self, messages, system=None, temperature=0.7, format_json=False):
        return (
            '{"monster_id":"x1","name":"Tester","game_system":"adnd2e",'
            '"template_id":"t","background":"bg","statistics":{"hp":5},'
            '"abilities":["a"],"tactics":"run","treasure_notes":null}'
        )


def test_monster_generate_json(tmp_path: Path):
    corp = tmp_path / "corpus"
    corp.mkdir(parents=True)
    (corp / "hint.md").write_text("weak beast hp under 10", encoding="utf-8")
    eng = MonsterEngine(tmp_path, _FakeOllama())
    m = eng.generate("small beast", game_system="adnd2e")
    assert m["monster_id"] == "x1"
    assert m["statistics"]["hp"] == 5
