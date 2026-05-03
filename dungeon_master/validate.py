"""Campaign state JSON Schema validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import jsonschema

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = REPO_ROOT / "schemas" / "campaign_state.schema.json"
DEFAULT_DOCUMENT = REPO_ROOT / "schemas" / "examples" / "campaign_state.example.json"


def validate_dict(document: dict[str, Any], schema: dict[str, Any]) -> None:
    """Raise jsonschema.ValidationError if document does not match schema."""
    jsonschema.validate(document, schema)


def validate_paths(document_path: Path, schema_path: Path) -> int:
    """
    Validate a JSON file against a schema file.

    Returns:
        0 — valid
        1 — validation error
        2 — missing file or unreadable JSON
    """
    if not schema_path.is_file():
        print(f"Schema not found: {schema_path}", file=sys.stderr)
        return 2
    if not document_path.is_file():
        print(f"Document not found: {document_path}", file=sys.stderr)
        return 2

    try:
        with schema_path.open(encoding="utf-8") as f:
            schema = json.load(f)
        with document_path.open(encoding="utf-8") as f:
            document = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Could not read JSON: {e}", file=sys.stderr)
        return 2

    try:
        validate_dict(document, schema)
    except jsonschema.ValidationError as e:
        print(f"Validation failed: {document_path}", file=sys.stderr)
        print(e.message, file=sys.stderr)
        if e.json_path:
            print(f"  at JSON path: {e.json_path}", file=sys.stderr)
        if e.absolute_path:
            parts = [str(p) for p in e.absolute_path if str(p) != "#"]
            if parts:
                print(f"  at schema path: {'/'.join(parts)}", file=sys.stderr)
        return 1

    print(f"OK: {document_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate campaign state JSON against the project schema.",
    )
    parser.add_argument(
        "document",
        nargs="?",
        type=Path,
        default=DEFAULT_DOCUMENT,
        help=f"JSON file to validate (default: {DEFAULT_DOCUMENT.relative_to(REPO_ROOT)})",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=DEFAULT_SCHEMA,
        help=f"JSON Schema file (default: {DEFAULT_SCHEMA.relative_to(REPO_ROOT)})",
    )
    args = parser.parse_args(argv)
    return validate_paths(args.document.resolve(), args.schema.resolve())
