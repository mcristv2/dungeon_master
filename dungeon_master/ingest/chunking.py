"""Split long text into overlapping chunks for retrieval-friendly corpora."""

from __future__ import annotations


def chunk_text(
    text: str,
    *,
    max_chars: int = 6000,
    overlap: int = 400,
) -> list[str]:
    """
    Character-based chunking with overlap. Prefer breaking on paragraph boundaries when possible.
    """
    t = text.strip()
    if not t:
        return []
    if len(t) <= max_chars:
        return [t]

    chunks: list[str] = []
    i = 0
    n = len(t)
    while i < n:
        j = min(i + max_chars, n)
        piece = t[i:j]
        if j < n:
            para = piece.rfind("\n\n")
            if para > max_chars // 2:
                piece = piece[:para]
                j = i + para
            else:
                sp = piece.rfind(" ")
                if sp > max_chars // 2:
                    piece = piece[:sp]
                    j = i + sp
        piece = piece.strip()
        if not piece:
            i = max(i + 1, j)
            continue
        chunks.append(piece)
        if j >= n:
            break
        stride = j - overlap
        if stride <= i:
            stride = j
        i = stride
    return chunks
