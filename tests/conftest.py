"""Shared fixtures for campaign state tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from dungeon_master.validate import DEFAULT_DOCUMENT, DEFAULT_SCHEMA

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def schema() -> dict[str, Any]:
    with DEFAULT_SCHEMA.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def example_document() -> dict[str, Any]:
    with DEFAULT_DOCUMENT.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def example_path() -> Path:
    return DEFAULT_DOCUMENT


@pytest.fixture
def schema_path() -> Path:
    return DEFAULT_SCHEMA
