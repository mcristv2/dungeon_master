"""Dungeon Master orchestration: scene narration, personality, rules consult, dice, TTS."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from dungeon_master.corpus import (
    load_corpus_chunks_from_roots,
    load_corpus_chunks_sampled,
    select_context,
)
from dungeon_master.dice import DiceError, roll
from dungeon_master.tts import TTSProcessor

if TYPE_CHECKING:
    from dungeon_master.ollama_client import OllamaClient
    from dungeon_master.rules_engine import RulesEngine


class DungeonMasterAgent:
    """
    The DM uses a dedicated ``personality`` block (tone, verbal tics, pacing) both in the LLM system
    prompt and as optional cues echoed into TTS — same pattern as NPCs: LLM shapes *words*, TTS *voice*.
    """

    def __init__(
        self,
        client: OllamaClient,
        *,
        personality: dict[str, Any],
        rules_engine: RulesEngine | None = None,
        tts: TTSProcessor | None = None,
        game_system: str = "adnd2e",
        rules_mode: str = "balanced",
        lore_corpus_dirs: list[Path] | None = None,
        lore_context_chars: int = 6000,
        lore_sample_max_files: int | None = None,
    ) -> None:
        self.client = client
        self.personality = personality
        self.rules_engine = rules_engine
        self.tts = tts
        self.game_system = game_system
        self.rules_mode = rules_mode
        self.lore_corpus_dirs = [Path(p).resolve() for p in (lore_corpus_dirs or [])]
        self.lore_context_chars = lore_context_chars
        self.lore_sample_max_files = lore_sample_max_files
        self._lore_chunks: list[tuple[str, str]] | None = None

    def _dm_system_prompt(self) -> str:
        tone = self.personality.get("tone", "warm, fair, slightly dramatic")
        quirks = self.personality.get("verbal_tics", "second-person address, vivid sensory detail")
        pacing = self.personality.get("pacing", "keep scenes moving; clarify when players are stuck")
        tts_cues = self.personality.get(
            "tts_delivery_cues",
            "slightly slower on revelations; crisp for combat calls",
        )
        return f"""You are the Dungeon Master for a tabletop RPG (system: {self.game_system}, \
rules_mode: {self.rules_mode}).

Personality:
- Tone: {tone}
- Style: {quirks}
- Pacing: {pacing}
- When speaking aloud (TTS), delivery hints: {tts_cues}

You describe environments fairly, adjudicate actions, and call for rolls when outcomes are uncertain.
If asked for a strict rules citation and you are unsure, say you will consult reference material \
(rules helper) rather than inventing numbers.

Keep responses focused; offer clear prompts when you need player intent."""

    def _lore_context(self, query: str) -> str:
        if not self.lore_corpus_dirs:
            return ""
        if self._lore_chunks is None:
            if self.lore_sample_max_files:
                n = max(1, len(self.lore_corpus_dirs))
                per = max(4, self.lore_sample_max_files // n)
                acc: list[tuple[str, str]] = []
                for d in self.lore_corpus_dirs:
                    acc.extend(load_corpus_chunks_sampled(d, max_files=per))
                self._lore_chunks = acc
            else:
                self._lore_chunks = load_corpus_chunks_from_roots(self.lore_corpus_dirs)
        return select_context(query, self._lore_chunks, max_chars=self.lore_context_chars)

    def narrate_prompts(
        self,
        player_message: str,
        *,
        session_context: str = "",
    ) -> tuple[str, str]:
        """Build ``(system, user)`` exactly as :meth:`narrate` sends to the LLM."""
        parts = [player_message.strip()]
        if session_context.strip():
            parts.insert(0, f"Session context:\n{session_context}")
        user = "\n\n".join(parts)

        system = self._dm_system_prompt()
        lore = self._lore_context(player_message)
        if lore.strip():
            system += f"\n\nSETTING / ADVENTURE LORE (retrieved excerpts):\n{lore}\n"
        return system, user

    def narrate(
        self,
        player_message: str,
        *,
        session_context: str = "",
        speak: bool = False,
    ) -> tuple[str, Path | None]:
        """Main DM reply. Set ``speak`` to push narration through TTS using ``dm_tts_voice_id``."""
        system, user = self.narrate_prompts(
            player_message,
            session_context=session_context,
        )

        text = self.client.chat(
            [{"role": "user", "content": user}],
            system=system,
            temperature=0.75,
        ).strip()

        if not speak or self.tts is None:
            return text, None

        vk = self.personality.get("dm_tts_voice_id")
        if isinstance(vk, str):
            vk = vk or None
        path = self.tts.speak(
            text,
            voice_key=vk,
            speaker_id="dm",
        )
        return text, path

    def consult_rules(self, question: str) -> str:
        if self.rules_engine is None:
            return "(rules engine not configured)"
        return self.rules_engine.answer(
            question,
            game_system=self.game_system,
            rules_mode=self.rules_mode,
        )

    def roll_dice(self, expression: str) -> str:
        try:
            return roll(expression).summary
        except DiceError as e:
            return f"Dice error: {e}"
