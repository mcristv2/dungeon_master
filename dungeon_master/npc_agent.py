"""Per-NPC conversational agent: in-character replies routed through TTS."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from dungeon_master.tts import TTSProcessor, voice_profile_from_npc_voice_notes

if TYPE_CHECKING:
    from dungeon_master.ollama_client import OllamaClient


class NPCPlayerAgent:
    """
    One instance per NPC. Frozen personality comes from the NPC record (especially ``voice_notes``).
    The dungeon master remains authoritative for world facts; this agent only produces dialogue.
    """

    def __init__(
        self,
        npc_record: dict[str, Any],
        client: OllamaClient,
        tts: TTSProcessor,
    ) -> None:
        self.npc_record = npc_record
        self.client = client
        self.tts = tts
        self.npc_id = str(npc_record.get("npc_id") or "npc")
        self._voice = voice_profile_from_npc_voice_notes(npc_record.get("voice_notes"))

    def _system_prompt(self) -> str:
        sheet = self.npc_record.get("sheet") or {}
        summary = sheet.get("summary", "")
        ext = sheet.get("extensions") or {}
        name = self.npc_record.get("name", "NPC")
        return f"""You are {name}, a non-player character in a tabletop RPG session.
Stay in character for all dialogue. Do not narrate the scene or other characters.
Do not contradict facts you know from your sheet; if the player references unknown world facts, \
deflect in character.

Speech style:
- Accent / dialect direction: {self._voice["accent"]}
- Voice personality: {self._voice["personality_cues"]}

Character sheet summary: {summary}
Additional notes: {ext}
"""

    def respond(
        self,
        player_line: str,
        *,
        scene_context: str = "",
        speak: bool = True,
    ) -> tuple[str, Path | None]:
        """
        Generate a short in-character reply. Optionally run through ``TTSProcessor``.

        Returns ``(text, audio_path_or_none)``.
        """
        user = player_line.strip()
        if scene_context.strip():
            user = f"Scene context for you (do not quote): {scene_context}\n\nPlayer says: {user}"

        text = self.client.chat(
            [{"role": "user", "content": user}],
            system=self._system_prompt(),
            temperature=0.85,
        ).strip()

        if not speak:
            return text, None

        vk = self._voice.get("tts_voice_id")
        if isinstance(vk, str):
            vk = vk or None
        path = self.tts.speak(
            text,
            voice_key=vk,
            speaker_id=f"npc_{self.npc_id}",
        )
        return text, path
