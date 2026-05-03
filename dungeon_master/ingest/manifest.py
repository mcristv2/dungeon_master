"""Track processed originals so incremental ingest skips unchanged files."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def file_sha256(path: Path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


@dataclass
class SourceRecord:
    relpath: str
    sha256: str
    bytes: int
    processed_at: str
    chunks: int = 0
    images: int = 0
    error: str | None = None


@dataclass
class Manifest:
    version: int = 1
    sources: dict[str, SourceRecord] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> Manifest:
        if not path.is_file():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        sources: dict[str, SourceRecord] = {}
        for k, v in (data.get("sources") or {}).items():
            sources[k] = SourceRecord(
                relpath=v["relpath"],
                sha256=v["sha256"],
                bytes=int(v.get("bytes", 0)),
                processed_at=v.get("processed_at", ""),
                chunks=int(v.get("chunks", 0)),
                images=int(v.get("images", 0)),
                error=v.get("error"),
            )
        return cls(version=int(data.get("version", 1)), sources=sources)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data: dict[str, Any] = {
            "version": self.version,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "sources": {
                k: {
                    "relpath": v.relpath,
                    "sha256": v.sha256,
                    "bytes": v.bytes,
                    "processed_at": v.processed_at,
                    "chunks": v.chunks,
                    "images": v.images,
                    "error": v.error,
                }
                for k, v in self.sources.items()
            },
        }
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)

    def needs_processing(self, relpath: str, path: Path) -> bool:
        try:
            st = path.stat()
        except OSError:
            return False
        if st.st_size == 0:
            return False
        rec = self.sources.get(relpath)
        if rec is None:
            return True
        if rec.error:
            return True
        try:
            digest = file_sha256(path)
        except OSError:
            return False
        return digest != rec.sha256
