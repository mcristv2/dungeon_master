"""JSON extraction."""

from __future__ import annotations

import pytest

from dungeon_master.json_util import parse_json_object


def test_parse_plain():
    assert parse_json_object('{"a": 1}') == {"a": 1}


def test_parse_fenced():
    raw = """```json
{"x": true}
```"""
    assert parse_json_object(raw) == {"x": True}


def test_parse_invalid():
    with pytest.raises(Exception):
        parse_json_object("not json")
