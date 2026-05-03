from pathlib import Path

from dungeon_master.dm_agent import DungeonMasterAgent


class _Fake:
    model = "fake"
    last_system: str = ""

    def chat(self, messages, system=None, temperature=0.7, format_json=False):
        _Fake.last_system = system or ""
        return "ok"


def test_dm_injects_lore(tmp_path: Path):
    lore = tmp_path / "lore"
    lore.mkdir()
    (lore / "a.md").write_text("The lost mine of Phandelver lies near Neverwinter.", encoding="utf-8")

    dm = DungeonMasterAgent(
        _Fake(),
        personality={"tone": "test"},
        lore_corpus_dirs=[lore],
        lore_context_chars=5000,
    )
    dm.narrate("We travel toward the lost mine.", speak=False)
    assert "Phandelver" in _Fake.last_system
