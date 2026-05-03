#!/usr/bin/env python3
"""Scan ``data/originals`` and write derived chunks + images to ``data/derived`` (see docs/ORIGINALS_INGEST.md)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dungeon_master.config import (  # noqa: E402
    DEFAULT_ROUTING_CONFIG,
    DERIVED_DATA_DIR,
    ORIGINALS_DIR,
)
from dungeon_master.ingest.pipeline import IngestConfig, run_ingest_batch  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--originals", type=Path, default=ORIGINALS_DIR, help="source tree (read-only)")
    ap.add_argument("--derived", type=Path, default=DERIVED_DATA_DIR, help="output manifest, chunks, images")
    ap.add_argument(
        "--routing",
        type=Path,
        default=None,
        help=f"YAML routing (default: {DEFAULT_ROUTING_CONFIG})",
    )
    ap.add_argument(
        "--watch",
        type=int,
        default=0,
        metavar="SEC",
        help="re-run ingest every SEC seconds (use during long copies; 0 = run once)",
    )
    ap.add_argument("--force", action="store_true", help="reprocess every file even if unchanged")
    ap.add_argument("--chunk-size", type=int, default=6000)
    ap.add_argument("--chunk-overlap", type=int, default=400)
    ap.add_argument(
        "--shard-every",
        type=int,
        default=250,
        help="put chunks into part_XXX subfolders (0 = disable sharding)",
    )
    args = ap.parse_args()

    routing = args.routing
    if routing is None and DEFAULT_ROUTING_CONFIG.is_file():
        routing = DEFAULT_ROUTING_CONFIG

    def progress(msg: str) -> None:
        print(msg, flush=True)

    cfg = IngestConfig(
        originals_root=args.originals.resolve(),
        derived_root=args.derived.resolve(),
        routing_config_path=routing,
        chunk_max_chars=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        shard_every=max(0, args.shard_every),
        force=args.force,
        on_progress=progress,
    )

    if args.watch <= 0:
        run_ingest_batch(cfg)
        return 0

    while True:
        run_ingest_batch(cfg)
        time.sleep(args.watch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
