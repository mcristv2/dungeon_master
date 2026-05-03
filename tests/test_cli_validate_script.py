"""Integration tests for scripts/validate_state.py and validate.main."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from dungeon_master.validate import main as validate_main

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "validate_state.py"
EXAMPLE = REPO_ROOT / "schemas" / "examples" / "campaign_state.example.json"


def test_validate_main_zero_on_example(capsys: pytest.CaptureFixture[str]) -> None:
    code = validate_main([str(EXAMPLE)])
    assert code == 0
    out = capsys.readouterr().out
    assert "OK:" in out


def test_validate_main_nonzero_on_empty_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "empty.json"
    bad.write_text("{}", encoding="utf-8")
    code = validate_main([str(bad)])
    assert code == 1
    err = capsys.readouterr().err
    assert "Validation failed" in err


@pytest.mark.skipif(not SCRIPT.is_file(), reason="validate_state.py missing")
def test_cli_exits_zero_on_valid_example() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(EXAMPLE)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "OK:" in proc.stdout


@pytest.mark.skipif(not SCRIPT.is_file(), reason="validate_state.py missing")
def test_cli_exits_nonzero_on_invalid_file(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(bad)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
