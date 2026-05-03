"""Format-specific text and image extraction. Does not write under data/originals."""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PageText:
    page: int
    text: str


@dataclass(frozen=True)
class ExtractedImage:
    page: int
    image_index: int
    data: bytes
    ext: str


@dataclass
class ExtractionResult:
    pages: list[PageText]
    images: list[ExtractedImage]
    source_kind: str


def extract_plain(path: Path) -> ExtractionResult:
    raw = path.read_text(encoding="utf-8", errors="replace")
    return ExtractionResult(
        pages=[PageText(1, raw)],
        images=[],
        source_kind="text",
    )


def extract_pdf(path: Path) -> ExtractionResult:
    import fitz  # PyMuPDF

    pages: list[PageText] = []
    images: list[ExtractedImage] = []
    doc = fitz.open(path)
    try:
        for pi in range(len(doc)):
            page = doc[pi]
            pno = pi + 1
            text = page.get_text("text") or ""
            pages.append(PageText(pno, text))
            for ii, img in enumerate(page.get_images(full=True) or []):
                xref = img[0]
                try:
                    base = doc.extract_image(xref)
                except Exception:
                    continue
                data = base.get("image") or b""
                if not data:
                    continue
                ext = (base.get("ext") or "png").lower()
                if ext not in ("png", "jpeg", "jpg", "webp"):
                    ext = "png"
                images.append(ExtractedImage(page=pno, image_index=ii, data=data, ext=ext))
    finally:
        doc.close()
    return ExtractionResult(pages=pages, images=images, source_kind="pdf")


def extract_epub(path: Path) -> ExtractionResult:
    import ebooklib
    from bs4 import BeautifulSoup
    from ebooklib import epub

    book = epub.read_epub(path)
    parts: list[str] = []
    for item in book.get_items():
        if item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        soup = BeautifulSoup(item.get_content(), "html.parser")
        parts.append(soup.get_text("\n", strip=True))
    text = "\n\n".join(parts)
    return ExtractionResult(
        pages=[PageText(1, text)],
        images=[],
        source_kind="epub",
    )


def extract_zip(path: Path) -> ExtractionResult:
    """Flatten text files inside zip (no nested binary extraction)."""
    texts: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        for name in sorted(zf.namelist()):
            if name.endswith("/"):
                continue
            low = name.lower()
            if not low.endswith((".txt", ".md", ".html", ".htm")):
                continue
            try:
                data = zf.read(name).decode("utf-8", errors="replace")
            except KeyError:
                continue
            texts.append(f"--- {name} ---\n{data}")
    return ExtractionResult(
        pages=[PageText(1, "\n\n".join(texts))],
        images=[],
        source_kind="zip_text",
    )


def extract_auto(path: Path) -> ExtractionResult:
    suf = path.suffix.lower()
    if suf in (".txt", ".md", ".markdown"):
        return extract_plain(path)
    if suf == ".pdf":
        return extract_pdf(path)
    if suf == ".epub":
        return extract_epub(path)
    if suf == ".zip":
        return extract_zip(path)
    raise ValueError(f"unsupported extension for ingest: {path.suffix}")


def combine_pages_with_markers(pages: list[PageText]) -> str:
    parts: list[str] = []
    for p in pages:
        parts.append(f"\n\n<!-- page:{p.page} -->\n\n")
        parts.append(p.text)
    return "".join(parts).strip()


def page_range_for_chunk(chunk: str) -> tuple[int | None, int | None]:
    nums = [int(m.group(1)) for m in re.finditer(r"<!--\s*page:(\d+)\s*-->", chunk)]
    if not nums:
        return None, None
    return min(nums), max(nums)


def safe_image_filename(page: int, image_index: int, ext: str) -> str:
    e = ext if ext.startswith(".") else f".{ext}"
    return f"p{page:04d}_img{image_index:02d}{e}"
