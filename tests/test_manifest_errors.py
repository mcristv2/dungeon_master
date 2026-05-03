from pathlib import Path

from dungeon_master.ingest.manifest import Manifest, SourceRecord


def test_needs_processing_retries_after_error(tmp_path: Path):
    p = tmp_path / "f.txt"
    p.write_text("x", encoding="utf-8")
    m = Manifest()
    m.sources["f.txt"] = SourceRecord(
        relpath="f.txt",
        sha256="abc",
        bytes=1,
        processed_at="",
        error="locked",
    )
    assert m.needs_processing("f.txt", p) is True
