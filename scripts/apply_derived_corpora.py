#!/usr/bin/env python3
"""Copy ``data/derived/by_agent/...`` into live corpus folders the engines already load."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dungeon_master.config import DATA_DIR, DERIVED_DATA_DIR  # noqa: E402


def dest_for_agent(agent: str, game_system: str) -> Path:
    """Map derived agent bucket + game_system to a repo corpus directory."""
    if agent == "rules":
        return DATA_DIR / "rules" / game_system / "ingested"
    if agent == "monsters":
        return DATA_DIR / "monsters" / "corpus" / game_system / "ingested"
    if agent == "npcs":
        return DATA_DIR / "npcs" / "corpus" / "ingested" / game_system
    if agent == "dm_lore":
        return DATA_DIR / "dm_lore" / game_system / "ingested"
    return DATA_DIR / "derived_agents" / agent / game_system / "ingested"


def sync_agent_tree(src: Path, dest: Path, *, dry_run: bool) -> int:
    n = 0
    if not src.is_dir():
        return 0
    for f in src.rglob("*.md"):
        rel = f.relative_to(src)
        out = dest / rel
        if dry_run:
            print(f"would copy {f} -> {out}")
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out)
        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--derived", type=Path, default=DERIVED_DATA_DIR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    base = (args.derived / "by_agent").resolve()
    if not base.is_dir():
        print(f"nothing to sync: {base} missing (run scripts/ingest_originals.py first)", file=sys.stderr)
        return 1

    total = 0
    for agent_dir in sorted(base.iterdir()):
        if not agent_dir.is_dir():
            continue
        agent = agent_dir.name
        for gs_dir in sorted(agent_dir.iterdir()):
            if not gs_dir.is_dir():
                continue
            game_system = gs_dir.name
            dest = dest_for_agent(agent, game_system)
            c = sync_agent_tree(gs_dir, dest, dry_run=args.dry_run)
            if c:
                print(f"{agent}/{game_system}: {c} files -> {dest}")
            total += c

    print(f"done: {total} markdown files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
