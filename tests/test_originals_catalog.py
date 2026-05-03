"""Originals path safety and listing."""

from __future__ import annotations

import pytest

from dungeon_master.web import originals_catalog


def test_resolve_rejects_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(originals_catalog, "ORIGINALS_DIR", tmp_path)
    (tmp_path / "safe.txt").write_text("x", encoding="utf-8")
    p = originals_catalog.resolve_original("safe.txt")
    assert p.name == "safe.txt"

    with pytest.raises(ValueError):
        originals_catalog.resolve_original("../safe.txt")

    with pytest.raises(ValueError):
        originals_catalog.resolve_original("nope/missing.txt")


def test_scan_empty_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(originals_catalog, "ORIGINALS_DIR", tmp_path)
    assert originals_catalog.scan_originals() == []
