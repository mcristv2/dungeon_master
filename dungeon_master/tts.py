"""Text-to-speech processor with pluggable backends (offline tests, pyttsx3, or noop file sink)."""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from dungeon_master.config import SAVES_DIR


class TTSBackend(ABC):
    @abstractmethod
    def synthesize(self, text: str, out_path: Path, *, voice_key: str | None) -> None:
        raise NotImplementedError


class NoopBackend(TTSBackend):
    """Writes plain text next to where audio would go (useful for CI and headless runs)."""

    def synthesize(self, text: str, out_path: Path, *, voice_key: str | None) -> None:
        out_path = out_path.with_suffix(".txt")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        meta = f"voice_key={voice_key!r}\n\n{text}"
        out_path.write_text(meta, encoding="utf-8")


class Pyttsx3Backend(TTSBackend):
    """Windows/macOS/Linux via pyttsx3 (install optional: ``pip install pyttsx3``)."""

    def synthesize(self, text: str, out_path: Path, *, voice_key: str | None) -> None:
        import pyttsx3

        out_path.parent.mkdir(parents=True, exist_ok=True)
        # pyttsx3 expects WAV path without odd extensions
        wav = out_path.with_suffix(".wav")
        engine = pyttsx3.init()
        try:
            if voice_key:
                for v in engine.getProperty("voices"):
                    if voice_key.lower() in (v.id or "").lower() or voice_key.lower() in (
                        v.name or ""
                    ).lower():
                        engine.setProperty("voice", v.id)
                        break
            engine.save_to_file(text, str(wav))
            engine.runAndWait()
        finally:
            try:
                engine.stop()
            except Exception:
                pass


def voice_profile_from_npc_voice_notes(voice_notes: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize voice_notes from an NPC sheet for TTS + prompting."""
    if not voice_notes:
        return {
            "accent": "neutral",
            "personality_cues": "clear and direct",
            "tts_voice_id": None,
        }
    return {
        "accent": str(voice_notes.get("accent") or ""),
        "personality_cues": str(voice_notes.get("personality_cues") or ""),
        "tts_voice_id": voice_notes.get("tts_voice_id"),
    }


class TTSProcessor:
    """
    High-level API: ``speak`` returns the path to the artifact (``.wav`` or ``.txt`` for noop).

    For Coqui XTTS or cloud providers, add a backend class and register it in ``_make_backend``.
    """

    def __init__(
        self,
        backend_name: str = "noop",
        *,
        output_dir: Path | None = None,
    ) -> None:
        self.output_dir = output_dir or (SAVES_DIR / "tts")
        self.backend_name = backend_name
        self._backend = _make_backend(backend_name)

    def speak(
        self,
        text: str,
        *,
        voice_key: str | None = None,
        speaker_id: str = "default",
    ) -> Path:
        """Synthesize ``text``; ``voice_key`` is backend-specific (SAPI voice id fragment, XTTS ref path, etc.)."""
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        base = self.output_dir / speaker_id / f"utt_{digest}"
        wav_base = base.with_suffix("")
        self._backend.synthesize(text.strip(), wav_base, voice_key=voice_key)
        # Backends may emit .wav or .txt (noop)
        for ext in (".wav", ".txt"):
            p = wav_base.with_suffix(ext)
            if p.is_file():
                return p
        raise RuntimeError("TTS backend did not produce an output file")


def _make_backend(name: str) -> TTSBackend:
    n = name.lower().strip()
    if n in ("noop", "none", "text"):
        return NoopBackend()
    if n in ("pyttsx3", "sapi", "local"):
        return Pyttsx3Backend()
    raise ValueError(f"unknown TTS backend: {name!r} (try noop, pyttsx3)")
