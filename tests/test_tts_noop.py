"""TTS noop backend."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.tts import TTSProcessor


def test_noop_writes_text(tmp_path: Path):
    tts = TTSProcessor(backend_name="noop", output_dir=tmp_path)
    p = tts.speak("Hello table", voice_key=None, speaker_id="npc_x")
    assert p.suffix == ".txt"
    assert "Hello table" in p.read_text(encoding="utf-8")
