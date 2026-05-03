"""Rules engine without Ollama."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.rules_engine import RulesEngine


def test_rules_engine_corpus_only(tmp_path: Path):
    adnd = tmp_path / "adnd2e"
    adnd.mkdir(parents=True)
    (adnd / "init.md").write_text("Initiative is rolled on 1d10 per side in this house rule.", encoding="utf-8")
    eng = RulesEngine(tmp_path, client=None)
    out = eng.answer("initiative?", game_system="adnd2e", rules_mode="strict")
    assert "1d10" in out
    assert "corpus only" in out
