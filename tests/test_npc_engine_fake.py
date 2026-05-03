"""NPC generator with stub LLM."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.npc_engine import NPCGenerator


class _Fake:
    model = "fake"

    def chat(self, messages, system=None, temperature=0.7, format_json=False):
        return (
            '{"npc_id":"n1","name":"Ada","status":"active",'
            '"voice_notes":{"accent":"soft","personality_cues":"kind","tts_voice_id":null},'
            '"sheet":{"game_system":"adnd2e","summary":"merchant","stats":{},'
            '"inventory":[],"conditions":[],"extensions":{}}}'
        )


def test_npc_generate(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    gen = NPCGenerator(_Fake(), corpus_root=tmp_path / "missing")
    n = gen.generate("a friendly merchant", game_system="adnd2e")
    assert n["npc_id"] == "n1"
    assert n["sheet"]["game_system"] == "adnd2e"
