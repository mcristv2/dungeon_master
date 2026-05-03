"""Ingest licensed originals from ``data/originals`` into derived training chunks (see docs/ORIGINALS_INGEST.md)."""

from dungeon_master.ingest.pipeline import IngestConfig, run_ingest_batch

__all__ = ["IngestConfig", "run_ingest_batch"]
