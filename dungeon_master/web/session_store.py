"""Load/save web UI session JSON (separate from strict campaign_state validation)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dungeon_master.config import DATA_DIR, DM_LORE_DIR, RULES_DATA_DIR, SAVES_DIR

SESSION_FILE = SAVES_DIR / "web_session.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_session() -> dict[str, Any]:
    return {
        "version": 1,
        "updated_at": _utc_now(),
        "dm": {
            "tone": "cinematic, clear stakes",
            "verbal_tics": "present tense; vivid sensory detail",
            "pacing": "short beats; keep math legible",
            "rules_mode": "balanced",
            "tts_delivery_cues": "crisp for combat calls",
            "ollama_model": "",
            "ollama_base_url": "",
            "num_predict": 256,
        },
        "game": {
            "system": "adnd2e",
            "campaign_name": "New Campaign",
            "campaign_id": f"camp_{uuid.uuid4().hex[:10]}",
            "worldbooks": {
                "include_dm_lore": True,
                "include_rules_corpus": True,
                "selected_paths": [],
                "extra_notes": "",
            },
        },
        "npc": {
            "accent_template": "neutral, intelligible",
            "personality_template": "professional, curious",
            "samples": [],
        },
        "party": [],
        "catalog": _default_catalog(),
        "shopkeeper": {
            "name": "Mara Copperpot",
            "tagline": "Pays fair coin for odd relics—if you can haggle.",
            "buy_rate_min": 0.35,
            "buy_rate_max": 0.58,
            "barter_step": 0.04,
            "current_buy_rate": 0.40,
            "charm_bonus": 0.0,
        },
    }


def _default_catalog() -> list[dict[str, Any]]:
    return [
        {
            "id": "gear_torch",
            "name": "Torch (6)",
            "price_gp": 1,
            "category": "adventuring",
            "description": "Wax-dipped; burns about an hour each.",
        },
        {
            "id": "gear_rations",
            "name": "Rations (1 day)",
            "price_gp": 5,
            "category": "supplies",
            "description": "Jerky, hardtack, and a pinch of salt.",
        },
        {
            "id": "gear_rope",
            "name": "Hempen rope (50 ft)",
            "price_gp": 1,
            "category": "adventuring",
            "description": "Coarse but reliable.",
        },
        {
            "id": "arm_leather",
            "name": "Leather armor",
            "price_gp": 10,
            "category": "armor",
            "description": "Supple, oiled; fits most medium humanoids.",
        },
        {
            "id": "wpn_shortsword",
            "name": "Shortsword",
            "price_gp": 10,
            "category": "weapons",
            "description": "Balanced blade; common mercenary kit.",
        },
        {
            "id": "misc_antitoxin",
            "name": "Antitoxin vial",
            "price_gp": 50,
            "category": "consumables",
            "description": "Grants advantage on poison saves for one hour (table rule).",
        },
        {
            "id": "rifts_canteen",
            "name": "Environmental canteen",
            "price_credits": 40,
            "price_gp": 0,
            "category": "tech",
            "description": "Rifts-style field gear; filters most particulates.",
        },
    ]


def load_session() -> dict[str, Any]:
    SAVES_DIR.mkdir(parents=True, exist_ok=True)
    if not SESSION_FILE.is_file():
        data = default_session()
        save_session(data)
        return data
    raw = SESSION_FILE.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        return default_session()
    return _migrate_session(data)


def _migrate_session(data: dict[str, Any]) -> dict[str, Any]:
    """Fill missing keys from defaults (non-destructive)."""
    base = default_session()
    merged = deep_merge(base, data)
    merged["version"] = max(int(merged.get("version") or 1), int(base["version"]))
    return merged


def deep_merge(base: Any, overlay: Any) -> Any:
    if isinstance(base, dict) and isinstance(overlay, dict):
        out = dict(base)
        for k, v in overlay.items():
            if k in out:
                out[k] = _deep_merge(out[k], v)
            else:
                out[k] = v
        return out
    return overlay


def save_session(data: dict[str, Any]) -> None:
    SAVES_DIR.mkdir(parents=True, exist_ok=True)
    data = dict(data)
    data["updated_at"] = _utc_now()
    tmp = SESSION_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SESSION_FILE)


def list_worldbook_roots(game_system: str) -> dict[str, list[dict[str, Any]]]:
    """Discover ingest folders under data/dm_lore and data/rules for a game_system slug."""
    gs = game_system.strip() or "adnd2e"
    out: dict[str, list[dict[str, Any]]] = {"dm_lore": [], "rules": []}
    for label, root in (("dm_lore", DM_LORE_DIR), ("rules", RULES_DATA_DIR)):
        base = root / gs
        if not base.is_dir():
            continue
        ingested = base / "ingested"
        if ingested.is_dir():
            parts = sorted({p.parent.name for p in ingested.rglob("*.md") if p.is_file()})
            for p in parts[:80]:
                rel = (ingested / p).relative_to(DATA_DIR)
                out[label].append(
                    {
                        "id": str(rel).replace("\\", "/"),
                        "name": p,
                        "path": str(rel).replace("\\", "/"),
                    }
                )
        if not out[label] and base.is_dir():
            md_count = len(list(base.rglob("*.md")))
            out[label].append(
                {
                    "id": f"{label}:{gs}:root",
                    "name": f"All markdown under {gs}/ ({md_count} files)",
                    "path": str(base.relative_to(DATA_DIR)).replace("\\", "/"),
                }
            )
    return out


def new_pc_stub(game_system: str, name: str, concept: str) -> dict[str, Any]:
    cid = f"pc_{uuid.uuid4().hex[:8]}"
    return {
        "character_id": cid,
        "player_label": "",
        "name": name.strip() or "Unnamed",
        "portrait_uri": None,
        "sheet": {
            "game_system": game_system,
            "summary": concept.strip() or "New adventurer",
            "stats": {"hp": 10, "ac": 10},
            "inventory": [],
            "conditions": [],
            "extensions": {
                "wallet": {"gp": 100, "credits": 0},
                "class": "",
                "level": 1,
            },
        },
    }


def new_npc_sample(game_system: str, name: str, role: str) -> dict[str, Any]:
    nid = f"npc_{uuid.uuid4().hex[:8]}"
    return {
        "npc_id": nid,
        "name": name.strip() or "Sample NPC",
        "status": "active",
        "voice_notes": {
            "accent": "neutral",
            "personality_cues": "measured, practical",
            "tts_voice_id": None,
        },
        "sheet": {
            "game_system": game_system,
            "summary": role.strip() or "Contact or rival",
            "stats": {"hp": 12, "ac": 10},
            "inventory": [],
            "conditions": [],
            "extensions": {"role": role, "notes": ""},
        },
    }
