"""Rules Q&A: context from external corpus + optional Ollama reasoning."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from dungeon_master.corpus import load_corpus_chunks, select_context

if TYPE_CHECKING:
    from dungeon_master.ollama_client import OllamaClient


class RulesEngine:
    """
    All rule text lives under ``corpus_root / game_system`` (e.g. ``data/rules/adnd2e``).
    Python code only orchestrates retrieval and prompting — never embeds the rules themselves.
    """

    def __init__(
        self,
        corpus_root: Path,
        *,
        client: OllamaClient | None = None,
        context_chars: int = 14_000,
    ) -> None:
        self.corpus_root = corpus_root
        self.client = client
        self.context_chars = context_chars

    def _system_path(self, game_system: str) -> Path:
        return self.corpus_root / game_system

    def load_chunks(self, game_system: str) -> list[tuple[str, str]]:
        return load_corpus_chunks(self._system_path(game_system))

    def build_context(self, game_system: str, question: str) -> str:
        chunks = self.load_chunks(game_system)
        return select_context(question, chunks, max_chars=self.context_chars)

    def answer(
        self,
        question: str,
        *,
        game_system: str,
        rules_mode: str = "balanced",
    ) -> str:
        """
        Return a rules clarification. If ``client`` is set, uses the LLM; otherwise returns
        retrieved excerpts only (offline / tests).
        """
        ctx = self.build_context(game_system, question)
        if not ctx.strip():
            ctx = (
                f"(No corpus files found under {self._system_path(game_system)!s}. "
                "Add markdown or .txt snippets — see docs/RULES_TRAINING.md.)"
            )

        if self.client is None:
            return f"[rules_mode={rules_mode} | corpus only]\n\n{ctx}"

        mode_hint = {
            "strict": "Cite procedure step-by-step when the corpus supports it; say when something is unclear.",
            "balanced": "Be accurate to the corpus; practical table advice welcome.",
            "narrative": "Give one clear ruling and keep it brief unless the corpus demands detail.",
        }.get(rules_mode, "Be practical and faithful to the excerpts.")

        system = f"""You are a tabletop rules assistant. Answer ONLY using the CONTEXT excerpts below \
plus general logical inference. If CONTEXT is missing a rule, say so. {mode_hint}

CONTEXT:
{ctx}
"""
        return self.client.chat(
            [{"role": "user", "content": question}],
            system=system,
            temperature=0.3,
        )
