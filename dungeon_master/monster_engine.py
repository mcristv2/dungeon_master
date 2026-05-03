"""Monster generation: templates and examples live under ``data/monsters`` (separate from code)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from dungeon_master.corpus import load_corpus_chunks, select_context
from dungeon_master.json_util import parse_json_object

if TYPE_CHECKING:
    from dungeon_master.ollama_client import OllamaClient


MONSTER_JSON_INSTRUCTIONS = """Return a single JSON object with keys:
- monster_id: short slug (ascii, no spaces)
- name: string
- game_system: "adnd2e" or "rifts"
- template_id: which template style you used (string)
- background: 2-4 sentences of ecology / motive / hook
- statistics: object with numeric or string stats appropriate to the system (HP, AC, attacks, etc.)
- abilities: array of short strings (special abilities)
- tactics: one paragraph default combat behavior
- treasure_notes: string or null
Do not include markdown or prose outside the JSON."""


class MonsterEngine:
    """
    Training data layout (configurable via ``corpus_root``):

    - ``corpus/`` — markdown/.txt examples, stat block styles, flavor tables (loaded for context)
    - ``templates/`` — optional JSON files describing mechanical skeletons (also loaded as text)
    """

    def __init__(
        self,
        corpus_root: Path,
        client: OllamaClient,
        *,
        context_chars: int = 16_000,
    ) -> None:
        self.corpus_root = corpus_root
        self.client = client
        self.context_chars = context_chars

    def _chunks(self) -> list[tuple[str, str]]:
        paths = [
            self.corpus_root / "corpus",
            self.corpus_root / "templates",
        ]
        out: list[tuple[str, str]] = []
        for p in paths:
            out.extend(load_corpus_chunks(p))
        return out

    def build_context(self, brief: str) -> str:
        return select_context(brief, self._chunks(), max_chars=self.context_chars)

    def generate(
        self,
        brief: str,
        *,
        game_system: str,
    ) -> dict[str, Any]:
        ctx = self.build_context(brief)
        if not ctx.strip():
            ctx = (
                f"(No monster corpus under {self.corpus_root / 'corpus'!s}. "
                "Add templates and examples — see docs/MONSTER_TRAINING.md.)"
            )

        system = f"""You are a monster designer for tabletop RPGs. Use CONTEXT for tone, \
structure, and stat conventions. game_system for this request: {game_system}.

{MONSTER_JSON_INSTRUCTIONS}

CONTEXT:
{ctx}
"""
        raw = self.client.chat(
            [{"role": "user", "content": f"Create a monster: {brief}"}],
            system=system,
            temperature=0.75,
            format_json=True,
        )
        return parse_json_object(raw)
