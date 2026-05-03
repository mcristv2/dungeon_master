"""Discover and safely serve files under data/originals for the web UI."""

from __future__ import annotations

from pathlib import Path

from dungeon_master.config import ORIGINALS_DIR

# Treat as viewable in the gallery (browser-dependent for PDF).
VIEW_EXTENSIONS = frozenset(
    {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf", ".html", ".htm"}
)


def _rel_posix(p: Path) -> str:
    return p.relative_to(ORIGINALS_DIR.resolve()).as_posix()


def scan_originals(*, max_files: int = 500) -> list[dict[str, str]]:
    """
    Return metadata for viewable files under ORIGINALS_DIR.

    Paths are POSIX relative strings from ``data/originals``.
    """
    base = ORIGINALS_DIR.resolve()
    if not base.is_dir():
        return []

    out: list[dict[str, str]] = []
    for f in sorted(base.rglob("*")):
        if not f.is_file():
            continue
        if f.suffix.lower() not in VIEW_EXTENSIONS:
            continue
        try:
            rel = _rel_posix(f.resolve())
        except ValueError:
            continue
        out.append(
            {
                "relpath": rel,
                "name": f.name,
                "ext": f.suffix.lower(),
                "category": rel.split("/")[0] if "/" in rel else "",
                "url": "/originals/view?path=" + quote_path(rel),
            }
        )
        if len(out) >= max_files:
            break
    return out


def quote_path(rel: str) -> str:
    from urllib.parse import quote

    return quote(rel, safe="")


def resolve_original(relpath: str) -> Path:
    """Resolve a relative path under ORIGINALS_DIR or raise ValueError."""
    base = ORIGINALS_DIR.resolve()
    if not base.is_dir():
        raise ValueError("originals directory missing")

    raw = (relpath or "").strip().replace("\\", "/").lstrip("/")
    if not raw or ".." in Path(raw).parts:
        raise ValueError("invalid path")

    full = (base / Path(raw)).resolve()
    full.relative_to(base)
    if not full.is_file():
        raise ValueError("not a file")
    return full


def media_type(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
    }.get(ext, "application/octet-stream")
