#!/usr/bin/env python3
r"""
Play the short tactical battle: two allies vs four monsters in a rain-slick alley.

This is the main entry point; implementation lives in ``play_short_combat_game``.

From repo root::

  python scripts/play_battle.py
  python scripts/play_battle.py --offline
  python scripts/play_battle.py --fixtures-only --num-predict 256 --keep-alive 30m -v

See ``python scripts/play_battle.py --help`` for all flags.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (REPO_ROOT, SCRIPTS_DIR):
    s = str(p)
    if s not in sys.path:
        sys.path.insert(0, s)

import play_short_combat_game as _battle  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(_battle.main())
