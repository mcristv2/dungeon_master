#!/usr/bin/env python3
"""Export derived markdown chunks to JSONL for external fine-tuning tools (LlamaFactory, Axolotl, etc.)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dungeon_master.config import DERIVED_DATA_DIR  # noqa: E402

_FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def strip_front_matter(text: str) -> tuple[dict | None, str]:
    m = _FRONT_MATTER_RE.match(text)
    if not m:
        return None, text
    try:
        import yaml

        meta = yaml.safe_load(m.group(1)) or {}
    except Exception:
        meta = {}
    return meta, text[m.end() :]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--derived", type=Path, default=DERIVED_DATA_DIR)
    ap.add_argument("--out", type=Path, required=True, help="output .jsonl path")
    ap.add_argument("--agent", type=str, default=None, help="filter: rules, monsters, npcs, dm_lore")
    ap.add_argument("--game-system", type=str, default=None, help="filter e.g. dnd5e")
    args = ap.parse_args()

    base = args.derived / "by_agent"
    if not base.is_dir():
        print(f"missing {base}", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with args.out.open("w", encoding="utf-8") as out_f:
        for agent_dir in sorted(base.iterdir()):
            if not agent_dir.is_dir():
                continue
            if args.agent and agent_dir.name != args.agent:
                continue
            for gs_dir in sorted(agent_dir.iterdir()):
                if not gs_dir.is_dir():
                    continue
                if args.game_system and gs_dir.name != args.game_system:
                    continue
                for f in sorted(gs_dir.rglob("*.md")):
                    raw = f.read_text(encoding="utf-8", errors="replace")
                    meta, body = strip_front_matter(raw)
                    row = {
                        "text": body.strip(),
                        "agent": agent_dir.name,
                        "game_system": gs_dir.name,
                        "source_file": str(f.relative_to(args.derived)),
                    }
                    if isinstance(meta, dict):
                        row["meta"] = meta
                    out_f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    n += 1

    print(f"wrote {n} lines to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
