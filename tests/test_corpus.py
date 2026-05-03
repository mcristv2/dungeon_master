"""Corpus loading and retrieval."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.corpus import load_corpus_chunks, select_context


def test_load_corpus_chunks(tmp_path: Path):
    (tmp_path / "a.md").write_text("initiative and surprise", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text("saving throws poison", encoding="utf-8")
    chunks = load_corpus_chunks(tmp_path)
    labels = {c[0] for c in chunks}
    assert "a.md" in labels
    assert "sub/b.txt" in labels


def test_select_context_orders_by_overlap(tmp_path: Path):
    chunks = [
        ("low", "fluff about taverns"),
        ("high", "initiative rolls and combat sequence"),
    ]
    ctx = select_context("How does initiative work?", chunks, max_chars=500)
    assert "initiative" in ctx
    assert "high" in ctx or "combat" in ctx
