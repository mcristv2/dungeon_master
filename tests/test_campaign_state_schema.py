"""Tests for campaign state JSON Schema validation."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Callable

import jsonschema
import pytest

from dungeon_master.validate import validate_dict, validate_paths

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"


def test_example_document_validates(example_document: dict[str, Any], schema: dict[str, Any]) -> None:
    validate_dict(example_document, schema)


def test_minimal_rifts_document_validates(schema: dict[str, Any]) -> None:
    path = FIXTURES / "minimal_valid_rifts.json"
    with path.open(encoding="utf-8") as f:
        doc = json.load(f)
    validate_dict(doc, schema)


def _strip_session(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    del out["session"]
    return out


def _party_as_string(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out["party"] = "not-an-array"
    return out


def _extra_root_property(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out["unknown_root_key"] = True
    return out


def _wrong_game_system(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out["game_system"] = "dnd5e"
    return out


@pytest.mark.parametrize(
    "mutator",
    [
        _strip_session,
        _party_as_string,
        _extra_root_property,
        _wrong_game_system,
    ],
)
def test_invalid_mutations_fail(
    example_document: dict[str, Any],
    schema: dict[str, Any],
    mutator: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    bad = mutator(example_document)
    with pytest.raises(jsonschema.ValidationError):
        validate_dict(bad, schema)


def test_empty_object_fails(schema: dict[str, Any]) -> None:
    with pytest.raises(jsonschema.ValidationError):
        validate_dict({}, schema)


def test_validate_paths_success(example_path: Path, schema_path: Path) -> None:
    assert validate_paths(example_path, schema_path) == 0


def test_validate_paths_missing_document(schema_path: Path, tmp_path: Path) -> None:
    missing = tmp_path / "nope.json"
    assert validate_paths(missing, schema_path) == 2


def test_validate_paths_missing_schema(example_path: Path, tmp_path: Path) -> None:
    missing = tmp_path / "nope.schema.json"
    assert validate_paths(example_path, missing) == 2


def test_validate_paths_invalid_json(tmp_path: Path, schema_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{ not json", encoding="utf-8")
    assert validate_paths(bad, schema_path) == 2
