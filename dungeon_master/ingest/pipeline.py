"""Orchestrate scanning originals, extraction, chunking, and derived writes."""

from __future__ import annotations

import hashlib
import re
import time
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import yaml

from dungeon_master.ingest.chunking import chunk_text
from dungeon_master.ingest.extractors import (
    combine_pages_with_markers,
    extract_auto,
    page_range_for_chunk,
    safe_image_filename,
)
from dungeon_master.ingest.manifest import Manifest, SourceRecord, file_sha256
from dungeon_master.ingest.routing import RouteResult, load_routing_config, route_source


def _posix_relpath(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _doc_slug(relpath: str) -> str:
    h = hashlib.sha256(relpath.encode("utf-8")).hexdigest()[:10]
    stem = Path(relpath).stem[:48]
    safe = re.sub(r"[^\w\-]+", "_", stem).strip("_") or "doc"
    return f"{safe}_{h}"


def _frontmatter(
    *,
    source_relpath: str,
    source_sha256: str,
    chunk_index: int,
    page_from: int | None,
    page_to: int | None,
    game_system: str,
    agents: tuple[str, ...],
    source_kind: str,
) -> str:
    meta = {
        "source_relpath": source_relpath,
        "source_sha256": source_sha256,
        "chunk_index": chunk_index,
        "page_from": page_from,
        "page_to": page_to,
        "game_system": game_system,
        "agents": list(agents),
        "source_kind": source_kind,
    }
    return "---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n\n"


@dataclass
class IngestConfig:
    originals_root: Path
    derived_root: Path
    routing_config_path: Path | None = None
    chunk_max_chars: int = 6000
    chunk_overlap: int = 400
    shard_every: int = 250
    force: bool = False
    on_progress: Callable[[str], None] | None = None

    def log(self, msg: str) -> None:
        if self.on_progress:
            self.on_progress(msg)


def _retry_open_stat(path: Path, attempts: int = 5, delay: float = 2.0):
    last: OSError | None = None
    for _ in range(attempts):
        try:
            return path.stat()
        except OSError as e:
            last = e
            time.sleep(delay)
    if last:
        raise last
    raise RuntimeError("unreachable")


def _retry_digest(path: Path, attempts: int = 5, delay: float = 2.0) -> str:
    last: OSError | None = None
    for _ in range(attempts):
        try:
            return file_sha256(path)
        except OSError as e:
            last = e
            time.sleep(delay)
    if last:
        raise last
    raise RuntimeError("unreachable")


def _iter_source_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    out: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        suf = p.suffix.lower()
        if suf not in (".pdf", ".epub", ".txt", ".md", ".markdown", ".zip"):
            continue
        out.append(p)
    return out


def _write_chunks_for_route(
    *,
    cfg: IngestConfig,
    route: RouteResult,
    doc_slug: str,
    source_relpath: str,
    digest: str,
    extraction: ExtractionResult,
    combined_text: str,
) -> tuple[int, int]:
    chunks = chunk_text(
        combined_text,
        max_chars=cfg.chunk_max_chars,
        overlap=cfg.chunk_overlap,
    )
    logical = len(chunks)
    files_written = 0
    for i, body in enumerate(chunks):
        pf, pt = page_range_for_chunk(body)
        fm = _frontmatter(
            source_relpath=source_relpath,
            source_sha256=digest,
            chunk_index=i,
            page_from=pf,
            page_to=pt,
            game_system=route.game_system,
            agents=route.agents,
            source_kind=extraction.source_kind,
        )
        content = fm + body.lstrip()
        shard_dir = ""
        if cfg.shard_every > 0:
            part = i // cfg.shard_every
            shard_dir = f"part_{part:03d}/"
        for agent in route.agents:
            agent_dir = cfg.derived_root / "by_agent" / agent / route.game_system / shard_dir
            agent_dir.mkdir(parents=True, exist_ok=True)
            out_name = f"{doc_slug}__{i:04d}.md"
            (agent_dir / out_name).write_text(content, encoding="utf-8")
            files_written += 1
    return logical, files_written


def _save_images(
    derived_root: Path,
    doc_slug: str,
    source_relpath: str,
    images: list,
) -> tuple[int, list[dict]]:
    img_root = derived_root / "images" / doc_slug
    img_root.mkdir(parents=True, exist_ok=True)
    index_entries: list[dict] = []
    count = 0
    for im in images:
        fn = safe_image_filename(im.page, im.image_index, im.ext)
        path = img_root / fn
        path.write_bytes(im.data)
        count += 1
        index_entries.append(
            {
                "file": path.relative_to(derived_root).as_posix(),
                "source_relpath": source_relpath,
                "page": im.page,
                "image_index": im.image_index,
            }
        )
    return count, index_entries


def run_ingest_batch(cfg: IngestConfig) -> Manifest:
    cfg.originals_root.mkdir(parents=True, exist_ok=True)
    cfg.derived_root.mkdir(parents=True, exist_ok=True)
    manifest_path = cfg.derived_root / "manifest.json"
    image_index_path = cfg.derived_root / "image_index.jsonl"

    routing_cfg = load_routing_config(cfg.routing_config_path)
    manifest = Manifest.load(manifest_path)
    files = _iter_source_files(cfg.originals_root)
    cfg.log(f"found {len(files)} ingestible files under {cfg.originals_root}")

    new_image_lines: list[str] = []
    for path in files:
        try:
            rel = _posix_relpath(path, cfg.originals_root)
        except ValueError:
            continue
        if not cfg.force and not manifest.needs_processing(rel, path):
            cfg.log(f"skip unchanged: {rel}")
            continue

        cfg.log(f"processing: {rel}")
        try:
            st = _retry_open_stat(path)
            digest = _retry_digest(path)
        except OSError as e:
            cfg.log(f"  ! unreadable (will retry later): {e}")
            manifest.sources[rel] = SourceRecord(
                relpath=rel,
                sha256="",
                bytes=0,
                processed_at=datetime.now(timezone.utc).isoformat(),
                error=str(e),
            )
            manifest.save(manifest_path)
            continue

        slug = _doc_slug(rel)
        route = route_source(rel, routing_cfg)

        try:
            extraction = extract_auto(path)
        except Exception as e:
            cfg.log(f"  ! extract failed: {e}")
            manifest.sources[rel] = SourceRecord(
                relpath=rel,
                sha256=digest,
                bytes=st.st_size,
                processed_at=datetime.now(timezone.utc).isoformat(),
                error=str(e),
            )
            manifest.save(manifest_path)
            continue

        combined = combine_pages_with_markers(extraction.pages)
        img_count, img_entries = _save_images(cfg.derived_root, slug, rel, extraction.images)
        for entry in img_entries:
            new_image_lines.append(json.dumps(entry, ensure_ascii=False))

        n_logical, n_files = _write_chunks_for_route(
            cfg=cfg,
            route=route,
            doc_slug=slug,
            source_relpath=rel,
            digest=digest,
            extraction=extraction,
            combined_text=combined,
        )

        manifest.sources[rel] = SourceRecord(
            relpath=rel,
            sha256=digest,
            bytes=st.st_size,
            processed_at=datetime.now(timezone.utc).isoformat(),
            chunks=n_logical,
            images=img_count,
            error=None,
        )
        manifest.save(manifest_path)
        cfg.log(f"  ok logical_chunks={n_logical} files_written={n_files} images={img_count}")

    if new_image_lines:
        with image_index_path.open("a", encoding="utf-8") as f:
            for line in new_image_lines:
                f.write(line + "\n")

    return manifest
