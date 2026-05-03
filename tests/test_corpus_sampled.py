from pathlib import Path

from dungeon_master.corpus import load_corpus_chunks_sampled


def test_sampled_caps_files(tmp_path: Path):
    d = tmp_path / "c"
    d.mkdir()
    for i in range(20):
        (d / f"{i}.md").write_text(f"doc {i}", encoding="utf-8")
    chunks = load_corpus_chunks_sampled(d, max_files=5, rng=__import__("random").Random(0))
    assert len(chunks) == 5
