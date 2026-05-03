from dungeon_master.ingest.chunking import chunk_text


def test_chunk_single():
    assert chunk_text("hello") == ["hello"]


def test_chunk_splits():
    big = "para one\n\n" + ("x" * 5000) + "\n\npara two\n\n" + ("y" * 5000)
    parts = chunk_text(big, max_chars=4000, overlap=100)
    assert len(parts) >= 2
    assert all(len(p) <= 4500 for p in parts)
