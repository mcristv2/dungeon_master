"""Map source paths to agent buckets and game_system labels."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class RouteResult:
    agents: tuple[str, ...]
    game_system: str


def _normalize_agent(name: str) -> str:
    n = name.strip().replace(" ", "_")
    return n.replace(":", "_")


def load_routing_config(path: Path | None) -> dict[str, Any]:
    if path is None or not path.is_file():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def infer_game_system_from_path(rel_posix: str) -> str | None:
    low = rel_posix.lower()
    if "rifts" in low:
        return "rifts"
    if "3.5" in low or "3.5e" in low:
        return "dnd35"
    if "5e" in low or "5 e" in low or "dandd 5" in low or "d&d 5" in low:
        return "dnd5e"
    if "ad&d" in low or "adnd" in low or "2nd" in low:
        return "adnd2e"
    return None


def route_source(rel_posix: str, cfg: dict[str, Any]) -> RouteResult:
    """
    ``rel_posix`` is relative to originals root, forward slashes.
    """
    low = rel_posix.lower()
    agents: list[str] | None = None
    game_system: str | None = None

    for rule in cfg.get("path_rules") or []:
        sub = (rule.get("contains") or "").lower()
        if sub and sub in low:
            if rule.get("agents"):
                agents = [_normalize_agent(a) for a in rule["agents"]]
            if rule.get("game_system"):
                game_system = str(rule["game_system"])

    default = cfg.get("default") or {}
    if agents is None:
        agents = [_normalize_agent(a) for a in (default.get("agents") or ["rules", "dm_lore"])]
    if game_system is None:
        gs = default.get("game_system")
        if gs:
            game_system = str(gs)
        else:
            game_system = infer_game_system_from_path(rel_posix) or "generic"

    return RouteResult(agents=tuple(agents), game_system=game_system)


def agent_output_dir(agent: str, game_system: str) -> Path:
    """Relative segment under by_agent/: agent may be rules_combat after normalization."""
    return Path(agent) / game_system
