"""Mage Arena II: the three followers, the imbued cape, and what the capes save."""

from __future__ import annotations

import random

import pytest
from helpers import do, output, player

from onlyrunes.content.wilderness.mage_arena_ii import IMBUED, PARTS
from onlyrunes.core.tables import SPELLS
from onlyrunes.systems.character.spells import cmd_spells, pay_runes
from onlyrunes.systems.quests.spawns import room_monsters


def _winner(level=80):
    p = player("mage_arena", level)
    p.kill_log["kolodion"] = 1
    return p


def test_the_followers_come_after_kolodion():
    assert set(PARTS.values()) <= set(room_monsters(_winner()))
    assert room_monsters(player("mage_arena", 80)) == ["kolodion"], "not before you beat him"
    assert room_monsters(_winner(74)) == ["kolodion"], "nor below magic 75"


def test_imbuing_takes_the_parts_and_the_cape():
    p = _winner()
    p.equipment["cape"] = "god cape"
    assert "justiciar's hand" in do(p, "imbue")
    for part in PARTS:
        p.add(part)
    do(p, "imbue")
    assert p.equipment["cape"] == IMBUED, "a worn cape stays on"
    assert not any(p.has(part) for part in PARTS)
    assert IMBUED in p.log_first
    assert "still need" in do(p, "imbue"), "and only once"


def test_without_a_god_cape_nothing_is_taken():
    p = _winner()
    for part in PARTS:
        p.add(part)
    assert "a god cape" in do(p, "imbue")
    assert all(p.has(part) for part in PARTS)


@pytest.mark.parametrize(
    ("cape", "free"), [(None, 0), ("god cape", 0.72), ("magic cape", 0.72), (IMBUED, 0.80)]
)
def test_a_cape_saves_runes(cape, free):
    random.seed(4)
    p = _winner(99)
    p.equipment["cape"] = cape
    runes = SPELLS["fire bolt"]["runes"]
    p.inventory = {rune: 100_000 for rune in runes}
    for _ in range(4000):
        assert pay_runes(p, runes)
    paid = (100_000 - p.count("chaos rune")) / 4000
    assert abs(1 - paid - free) < 0.03, f"{cape}: {1 - paid:.2f} free"


def test_a_cape_does_not_cast_without_runes():
    p = _winner()
    p.equipment["cape"] = IMBUED
    p.inventory = {}
    assert not any(pay_runes(p, SPELLS["fire bolt"]["runes"]) for _ in range(50))
    assert "80% of your casts free" in output(cmd_spells, p, "")
