from pathlib import Path

from dungeon_master.ingest.manifest import Manifest
from dungeon_master.ingest.pipeline import IngestConfig, run_ingest_batch


def test_ingest_plain_text_roundtrip(tmp_path: Path):
    orig = tmp_path / "originals"
    der = tmp_path / "derived"
    orig.mkdir()
    (orig / "note.txt").write_text("Chapter one.\n\n" + ("word " * 2000), encoding="utf-8")

    cfg = IngestConfig(
        originals_root=orig,
        derived_root=der,
        routing_config_path=None,
        chunk_max_chars=800,
        chunk_overlap=50,
        shard_every=0,
        force=True,
    )
    run_ingest_batch(cfg)

    m = Manifest.load(der / "manifest.json")
    assert len(m.sources) == 1
    rec = next(iter(m.sources.values()))
    assert rec.chunks >= 1
    assert rec.error is None

    rules = der / "by_agent" / "rules" / "generic"
    assert rules.is_dir()
    files = list(rules.glob("*.md"))
    assert files
    text = files[0].read_text(encoding="utf-8")
    assert "Chapter one" in text


def test_manifest_skips_unchanged(tmp_path: Path):
    orig = tmp_path / "originals"
    der = tmp_path / "derived"
    orig.mkdir()
    (orig / "a.txt").write_text("static", encoding="utf-8")
    cfg = IngestConfig(
        originals_root=orig,
        derived_root=der,
        routing_config_path=None,
        shard_every=0,
        force=False,
    )
    run_ingest_batch(cfg)
    run_ingest_batch(cfg)
    m = Manifest.load(der / "manifest.json")
    assert m.sources["a.txt"].chunks == 1
