"""Load rule and lore text from external data directories (no embedded rules in code)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable


def iter_corpus_files(root: Path, suffixes: tuple[str, ...] = (".md", ".txt")) -> list[Path]:
    """Sorted list of readable text files under ``root`` (recursive)."""
    if not root.is_dir():
        return []
    out: list[Path] = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in suffixes:
            out.append(p)
    return out


def load_corpus_chunks_from_roots(roots: list[Path]) -> list[tuple[str, str]]:
    """Merge several corpus directories (labels are ``root::relpath``)."""
    out: list[tuple[str, str]] = []
    for root in roots:
        if not root.is_dir():
            continue
        prefix = root.resolve().as_posix()
        for label, body in load_corpus_chunks(root):
            out.append((f"{prefix}::{label}", body))
    return out


def load_corpus_chunks(root: Path) -> list[tuple[str, str]]:
    """
    Return ``(source_label, text)`` for each file. ``source_label`` is a path relative to root.
    """
    chunks: list[tuple[str, str]] = []
    for path in iter_corpus_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        chunks.append((rel, text))
    return chunks


def _score_chunk(query: str, text: str) -> int:
    q = query.lower()
    words = re.findall(r"[a-z0-9]+", q)
    if not words:
        return 0
    low = text.lower()
    return sum(low.count(w) for w in words if len(w) > 2)


def select_context(
    query: str,
    chunks: Iterable[tuple[str, str]],
    *,
    max_chars: int = 12_000,
) -> str:
    """
    Cheap lexical retrieval: rank chunks by token overlap, concatenate until ``max_chars``.
    Suitable for feeding an LLM when you keep training data outside the engine.
    """
    scored: list[tuple[int, str, str]] = []
    for label, body in chunks:
        s = _score_chunk(query, body)
        scored.append((s, label, body))
    scored.sort(key=lambda t: t[0], reverse=True)

    parts: list[str] = []
    used = 0
    for _score, label, body in scored:
        header = f"--- {label} ---\n"
        block = header + body.strip() + "\n\n"
        if used + len(block) > max_chars:
            remain = max_chars - used - len(header)
            if remain > 200:
                parts.append(header + body.strip()[:remain] + "\n")
            break
        parts.append(block)
        used += len(block)
    return "".join(parts).strip()
