"""Dice roller tests."""

from __future__ import annotations

import random

import pytest

from dungeon_master.dice import DiceError, roll, roll_notation


def test_d20_implicit_count():
    r = roll("d20", rng=random.Random(42))
    assert r.expression == "d20"
    assert len(r.rolls) == 1
    assert 1 <= r.rolls[0] <= 20


def test_2d6_plus_mod():
    rng = random.Random(1)
    r = roll("2d6+3", rng=rng)
    assert r.modifier == 3
    assert len(r.rolls) == 2
    assert r.total == sum(r.rolls) + 3


def test_drop_lowest():
    rng = random.Random(0)
    r = roll("4d6dl1", rng=rng)
    assert len(r.rolls) == 4
    assert len(r.dropped) == 1
    assert r.total == sum(sorted(r.rolls)[1:])


def test_keep_highest_advantage():
    rng = random.Random(2)
    r = roll("2d20kh1", rng=rng)
    assert len(r.rolls) == 2
    assert r.total == max(r.rolls) + r.modifier


def test_invalid():
    with pytest.raises(DiceError):
        roll("0d6")
    with pytest.raises(DiceError):
        roll("dl+kh")
    with pytest.raises(DiceError):
        roll("2d6dl1kh1")


def test_roll_notation_multi():
    rng = random.Random(3)
    results = roll_notation("1d4, 1d4", rng=rng)
    assert len(results) == 2
