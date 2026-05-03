"""DM and NPC agents with fake Ollama."""

from __future__ import annotations

from dungeon_master.dm_agent import DungeonMasterAgent
from dungeon_master.npc_agent import NPCPlayerAgent
from dungeon_master.rules_engine import RulesEngine
from dungeon_master.tts import TTSProcessor


class _Fake:
    model = "fake"

    def __init__(self, reply: str) -> None:
        self._reply = reply

    def chat(self, messages, system=None, temperature=0.7, format_json=False):
        return self._reply


def test_dm_narrate(tmp_path):
    dm = DungeonMasterAgent(
        _Fake("You see a door."),
        personality={"tone": "noir"},
        rules_engine=None,
        tts=None,
        game_system="adnd2e",
    )
    text, audio = dm.narrate("I open the door.", speak=False)
    assert "door" in text
    assert audio is None


def test_dm_consult_rules(tmp_path: Path):
    rules_root = tmp_path / "rules"
    (rules_root / "adnd2e").mkdir(parents=True)
    (rules_root / "adnd2e" / "x.md").write_text("fire damage doubles on soaked targets", encoding="utf-8")
    dm = DungeonMasterAgent(
        _Fake("x"),
        personality={},
        rules_engine=RulesEngine(rules_root, client=None),
    )
    out = dm.consult_rules("fire and water?")
    assert "fire" in out.lower()


def test_npc_respond_with_tts_noop(tmp_path: Path):
    npc = {
        "npc_id": "g1",
        "name": "Grib",
        "voice_notes": {
            "accent": "nasal",
            "personality_cues": "short sentences",
            "tts_voice_id": None,
        },
        "sheet": {
            "game_system": "adnd2e",
            "summary": "goblin guard",
            "extensions": {},
        },
    }
    agent = NPCPlayerAgent(npc, _Fake("Halt! Who goes?"), TTSProcessor("noop", output_dir=tmp_path))
    text, path = agent.respond("We come in peace", speak=True)
    assert "Halt" in text
    assert path is not None
    assert path.suffix == ".txt"
