"""Tabletop dice expressions: NdM, modifiers, drop-lowest, keep-highest."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass


class DiceError(ValueError):
    """Invalid dice expression or impossible roll parameters."""


_DICE_RE = re.compile(
    r"^\s*(?:(?P<count>\d+)\s*)?d\s*(?P<sides>\d+)"
    r"(?P<mod>(?:\s*[+-]\s*\d+)?)"
    r"(?P<extra>(?:\s*dl\s*\d+|\s*kh\s*\d+)?)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DiceResult:
    """Outcome of one dice expression."""

    expression: str
    rolls: tuple[int, ...]
    dropped: tuple[int, ...]
    modifier: int
    total: int

    @property
    def summary(self) -> str:
        parts = [str(r) for r in self.rolls]
        if self.dropped:
            parts.append(f"(dropped: {', '.join(str(x) for x in self.dropped)})")
        base = "+".join(parts) if parts else "0"
        if self.modifier:
            sign = "+" if self.modifier > 0 else ""
            base = f"{base}{sign}{self.modifier}"
        return f"{self.expression} → [{base}] = {self.total}"


def roll(expression: str, rng: random.Random | None = None) -> DiceResult:
    """
    Roll a single dice expression.

    Supported forms (whitespace flexible):
    - ``d20`` or ``1d20``
    - ``2d6+3``, ``3d4-1``
    - ``4d6dl1`` — roll 4d6, drop lowest 1, sum the rest
    - ``2d20kh1`` — roll 2d20, keep highest 1 (advantage-style)

    ``dl`` and ``kh`` are mutually exclusive; ``dl`` applies to the pool before summing.
    """
    r = rng or random.Random()
    expr = expression.strip()
    if not expr:
        raise DiceError("empty expression")

    m = _DICE_RE.match(expr.replace(" ", ""))
    if not m:
        raise DiceError(f"unsupported dice expression: {expression!r}")

    count_s = m.group("count")
    count = int(count_s) if count_s else 1
    sides = int(m.group("sides"))
    if count < 1 or sides < 2:
        raise DiceError("need at least 1 die and sides >= 2")

    mod_raw = (m.group("mod") or "").replace(" ", "")
    modifier = int(mod_raw) if mod_raw else 0

    extra = (m.group("extra") or "").lower().replace(" ", "")
    drop_lowest = None
    keep_highest = None
    if "dl" in extra:
        dl_m = re.search(r"dl(\d+)", extra)
        if dl_m:
            drop_lowest = int(dl_m.group(1))
    if "kh" in extra:
        kh_m = re.search(r"kh(\d+)", extra)
        if kh_m:
            keep_highest = int(kh_m.group(1))

    if drop_lowest is not None and keep_highest is not None:
        raise DiceError("cannot combine dl and kh in one expression")
    if drop_lowest is not None:
        if drop_lowest < 1 or drop_lowest >= count:
            raise DiceError("dl must be >= 1 and < number of dice")
    if keep_highest is not None:
        if keep_highest < 1 or keep_highest > count:
            raise DiceError("kh must be between 1 and number of dice inclusive")

    rolls = tuple(r.randint(1, sides) for _ in range(count))
    dropped: tuple[int, ...] = ()

    if drop_lowest is not None:
        sorted_rolls = sorted(rolls)
        dropped = tuple(sorted_rolls[:drop_lowest])
        kept = tuple(sorted_rolls[drop_lowest:])
        total = sum(kept) + modifier
        return DiceResult(expression=expr, rolls=rolls, dropped=dropped, modifier=modifier, total=total)

    if keep_highest is not None:
        sorted_rolls = sorted(rolls, reverse=True)
        kept = sorted_rolls[:keep_highest]
        dropped = tuple(sorted_rolls[keep_highest:])
        total = sum(kept) + modifier
        return DiceResult(expression=expr, rolls=rolls, dropped=dropped, modifier=modifier, total=total)

    total = sum(rolls) + modifier
    return DiceResult(expression=expr, rolls=rolls, dropped=dropped, modifier=modifier, total=total)


def roll_notation(line: str, rng: random.Random | None = None) -> list[DiceResult]:
    """
    Roll multiple expressions separated by commas (e.g. ``1d8, 1d8``).
    """
    parts = [p.strip() for p in line.split(",") if p.strip()]
    return [roll(p, rng=rng) for p in parts]
