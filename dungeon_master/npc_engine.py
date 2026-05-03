"""NPC generation from concept; output shaped like campaign_state nonPlayerCharacter entries."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from dungeon_master.config import NPC_CORPUS_DIR
from dungeon_master.corpus import load_corpus_chunks, select_context
from dungeon_master.json_util import parse_json_object

if TYPE_CHECKING:
    from dungeon_master.ollama_client import OllamaClient


NPC_JSON_INSTRUCTIONS = """Return one JSON object with keys:
- npc_id: short slug
- name: display name
- status: one of "active", "background", "dead", "offscreen"
- voice_notes: object with accent, personality_cues, tts_voice_id (null or string path/key)
- sheet: object with game_system, summary, stats (object, optional), inventory (array of strings), \
conditions (array), extensions (object with class, level, notes, etc.)
Match game_system exactly to the requested system."""


class NPCGenerator:
    """Prompt + corpus under ``data/npcs/corpus`` (optional); keeps prompts in code only."""

    def __init__(
        self,
        client: OllamaClient,
        *,
        corpus_root: Path | None = None,
        context_chars: int = 10_000,
    ) -> None:
        self.client = client
        self.corpus_root = corpus_root if corpus_root is not None else NPC_CORPUS_DIR
        self.context_chars = context_chars

    def _context(self, concept: str) -> str:
        if not self.corpus_root.is_dir():
            return ""
        chunks = load_corpus_chunks(self.corpus_root)
        return select_context(concept, chunks, max_chars=self.context_chars)

    def generate(self, concept: str, *, game_system: str) -> dict[str, Any]:
        ctx = self._context(concept)
        ctx_block = f"\n\nCONTEXT:\n{ctx}" if ctx.strip() else ""
        system = f"""You design concise NPCs for tabletop play. {NPC_JSON_INSTRUCTIONS}
Requested game_system: {game_system}.{ctx_block}
"""
        raw = self.client.chat(
            [{"role": "user", "content": f"NPC concept: {concept}"}],
            system=system,
            temperature=0.8,
            format_json=True,
        )
        return parse_json_object(raw)
