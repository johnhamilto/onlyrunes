"""Casting: the autocast spell needs its level."""

from __future__ import annotations

from helpers import champion, do

from onlyrunes.core.player import Player
from onlyrunes.core.tables import SHOPS, SPELLS
from onlyrunes.core.xp import XP_TABLE


def test_autocast_needs_the_level():
    s = Player("Sparks")
    out = do(s, "autocast fire blast")
    assert s.autocast != "fire blast" and "need magic level" in out.lower(), (
        f"autocast refuses spells above your level: {out}"
    )
    assert "wind strike" in out, f"refusal lists what you CAN cast: {out}"
    s.skills["magic"] = XP_TABLE[60]  # fire blast needs 59
    out = do(s, "autocast fire blast")
    assert s.autocast == "fire blast", f"autocast allows it once levelled: {out}"


def test_the_best_spell_is_picked_for_you():
    pmw = champion("magic")
    assert pmw.autocast == "fire wave", f"style magic auto-picks the best spell: {pmw.autocast}"
    assert SPELLS["fire wave"]["max"] == 20, "fire wave caps at 20"
    assert "blood rune" in SHOPS["rune"], "blood runes purchasable"
    low = Player("Low2")
    do(low, "style magic")
    assert low.autocast == "wind strike", f"level-1 mage keeps wind strike: {low.autocast}"
