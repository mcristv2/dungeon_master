"""Save and load generated NPC and monster records as JSON files."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _safe_id(raw: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", raw.strip())[:120]
    return s or "unnamed"


def _atomic_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def save_npc(record: dict[str, Any], directory: Path) -> Path:
    """Write ``npc_record.schema.json``-shaped document; returns path written."""
    npc_id = str(record.get("npc_id") or record.get("id") or "npc")
    path = directory / "npcs" / f"{_safe_id(npc_id)}.json"
    rec = dict(record)
    rec.setdefault("saved_at", datetime.now(timezone.utc).isoformat())
    _atomic_write(path, rec)
    return path


def load_npc(npc_id: str, directory: Path) -> dict[str, Any]:
    path = directory / "npcs" / f"{_safe_id(npc_id)}.json"
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def list_saved_npcs(directory: Path) -> list[str]:
    root = directory / "npcs"
    if not root.is_dir():
        return []
    return sorted(p.stem for p in root.glob("*.json"))


def save_monster(record: dict[str, Any], directory: Path) -> Path:
    mid = str(record.get("monster_id") or record.get("id") or "monster")
    path = directory / "monsters" / f"{_safe_id(mid)}.json"
    rec = dict(record)
    rec.setdefault("saved_at", datetime.now(timezone.utc).isoformat())
    _atomic_write(path, rec)
    return path


def load_monster(monster_id: str, directory: Path) -> dict[str, Any]:
    path = directory / "monsters" / f"{_safe_id(monster_id)}.json"
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def list_saved_monsters(directory: Path) -> list[str]:
    root = directory / "monsters"
    if not root.is_dir():
        return []
    return sorted(p.stem for p in root.glob("*.json"))
