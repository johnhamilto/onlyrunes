"""Two-handed weapons leave no hand for a shield."""

from __future__ import annotations

import random

import pytest
from helpers import flat, kitted, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import session
from onlyrunes.systems.beta import cmd_devmax
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.records.examine import cmd_examine


@pytest.mark.parametrize(
    "n",
    [
        "bandos godsword",
        "magic shortbow",
        "granite maul",
        "zamorakian spear",
        "hill giant club",
        "karil's crossbow",
        "dharok's greataxe",
        "saradomin sword",
        "yew longbow",
        "guthan's warspear",
        "torag's hammers",
        "verac's flail",
        "saradomin godsword",
    ],
)
def test_it_needs_two_hands(n):
    assert ITEMS[n]["equip"].get("two_handed") is True, f"2h flag: {n}"


@pytest.mark.parametrize(
    "n",
    [
        "abyssal whip",
        "rune scimitar",
        "rune crossbow",
        "ahrim's staff",
        "dragon dagger",
        "bronze sword",
    ],
)
def test_it_needs_one_hand(n):
    assert not ITEMS[n]["equip"].get("two_handed"), f"1h: {n}"


def test_weapon_and_shield_make_room_for_each_other():
    p = kitted()
    p.add("rune kiteshield")
    p.add("bandos godsword")
    output(p.equip_item, "rune kiteshield", True)
    out = flat(output(p.equip_item, "bandos godsword"))
    assert p.equipment["shield"] is None and p.equipment["weapon"] == "bandos godsword", (
        f"2h evicts shield: {out}"
    )
    assert p.has("rune kiteshield"), "shield back in pack"
    assert "needs both hands" in out, f"message explains: {out}"

    out = flat(output(p.equip_item, "rune kiteshield"))
    assert p.equipment["weapon"] is None and p.equipment["shield"] == "rune kiteshield", (
        f"shield evicts 2h weapon: {out}"
    )
    assert p.has("bandos godsword"), "weapon back in pack"

    p.add("abyssal whip")
    output(p.equip_item, "abyssal whip", True)
    assert p.equipment["weapon"] == "abyssal whip" and p.equipment["shield"] == "rune kiteshield", (
        "1h + shield coexist"
    )


def test_the_best_gear_respects_it():
    melee = best_gear_for_style("melee")
    assert ITEMS[melee.get("weapon", "")]["equip"].get("two_handed") and "shield" not in melee, (
        f"melee BIS: 2h weapon, no shield: {melee.get('weapon')}"
    )
    ranged = best_gear_for_style("ranged")
    w = ranged.get("weapon", "")
    is2h = ITEMS[w]["equip"].get("two_handed", False)
    assert ("shield" not in ranged) == bool(is2h), "ranged BIS respects 2h"


def test_maxme_respects_it():
    session.beta = True
    for style in ("melee", "ranged", "magic"):
        q = Player("Max")
        q.style = style
        output(cmd_devmax, q, "")
        w = q.equipment["weapon"]
        assert not (ITEMS[w]["equip"].get("two_handed") and q.equipment["shield"]), (
            f"maxme: no shield with 2h: {w}"
        )


def test_a_bow_shoots():
    r = kitted(level=80)
    r.style = "ranged"
    r.add("magic shortbow")
    r.add("rune arrow", 100)
    output(r.equip_item, "magic shortbow", True)
    output(r.equip_item, "rune arrow", True)
    random.seed(1)
    m = new_monster(Player(), "cow")
    out = flat(output(resolve_player_hit, r, m))
    assert "shoot" in out or "glances" in out or "fail" in out, f"2h bow shoots fine: {out}"


def test_examine_says_so():
    out = flat(output(cmd_examine, kitted(), "bandos godsword"))
    assert "two-handed" in out, f"examine says two-handed: {out}"
