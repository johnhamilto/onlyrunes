"""Skillcape perks: worn, or hung on the cape rack at home."""

from __future__ import annotations

import pytest
from helpers import kitted, output, player, quietly, rolls, send_flat

from onlyrunes.core.player import Player, cape_perk, racked
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.monster_turn import ring_of_life
from onlyrunes.systems.house.cape_rack import CAPE_PERKS
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.skills.skillcapes import cmd_skillcape
from onlyrunes.systems.world.energy import step_energy
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_every_skill_has_a_perk():
    assert set(CAPE_PERKS) == set(SKILLS), "every skill has a perk"


def test_capes_on_the_rack_work_everywhere():
    p = player(
        "your_house",
        rune_bar=0,
        runecrafting_cape=1,
        smithing_cape=1,
        runite_ore=1,
        coal=4,
        cooking_cape=1,
    )
    assert send_flat(p, "rack all")[1]["failed"] and p.has("smithing cape"), "no rack yet"
    assert not cape_perk(p, "smithing"), "a carried cape does nothing"
    p.house = ["cape rack", "forge"]
    send_flat(p, "rack all")
    assert sorted(racked(p)) == ["cooking", "runecrafting", "smithing"] and not p.has(
        "cooking cape"
    ), f"all hang at once: {p.home}"
    p = player_from_json(player_to_json(p))
    with rolls(0.5):
        send_flat(p, "smelt rune bar")
    assert p.count("rune bar") == 1 and not p.has("coal"), f"half the coal: {p.inventory}"
    p.location = "air_altar"
    p.add("rune essence", 28)
    with rolls(0.5):
        send_flat(p, "craftrune")
    assert p.count("air rune") == 84 + 8, f"10% more runes, anywhere: {p.inventory}"
    p.location = "your_house"
    send_flat(p, "unrack smithing")
    assert p.has("smithing cape") and not cape_perk(p, "smithing"), "and back"
    p.equipment["cape"] = "agility cape"
    bare = player()
    assert step_energy(p) == step_energy(bare) * 0.75, "worn works too"


def test_cooking_cape():
    p = player("varrock_square", raw_shark=1, cooking_cape=0)
    p.equipment["cape"], p.fire = "cooking cape", {"room": "varrock_square", "left": 9}
    with rolls(0.0):
        send_flat(p, "cook raw shark")
    assert p.has("shark"), f"never burns: {p.inventory}"


def test_woodcutting_cape():
    p = player("lumbridge_forest", rune_axe=1)
    p.equipment["cape"] = "woodcutting cape"
    with rolls(0.0):
        send_flat(p, "chop oak")
    assert p.count("oak logs") == 2, f"an extra log: {p.inventory}"


def test_crafting_cape():
    p = player("varrock_square", diamond=0, uncut_diamond=1, chisel=1)
    p.equipment["cape"] = "crafting cape"
    with rolls(0.0):
        send_flat(p, "cut diamond")
    assert p.count("uncut diamond") == 1 and p.count("diamond") == 1, (
        f"the gem is kept, once: {p.inventory}"
    )


def test_defence_cape():
    p = player("lumbridge_castle")
    p.equipment["cape"], p.hp = "defence cape", 5
    assert quietly(ring_of_life, p) and p.equipment["cape"] == "defence cape", (
        "life saved, cape kept"
    )


def test_buying_a_cape():
    p = kitted("draynor_village", 80)
    out = output(cmd_skillcape, p, "cooking")
    assert "level 99" in out, f"cape refused below 99: {out}"
    p.skills["cooking"] = XP_TABLE[99]
    out = output(cmd_skillcape, p, "cooking")
    assert "99,000" in out, f"cape needs coins: {out}"
    p.add("coins", 200000)
    out = output(cmd_skillcape, p, "cooking")
    assert p.has("cooking cape"), f"cooking cape bought: {out}"
    output(p.equip_item, "cooking cape", True)
    assert p.equipment["cape"] == "cooking cape", "cape wearable at 99"
    assert p.equip_bonus("dslash") >= 9, "cape has +9 defences"
    out = output(cmd_talk, p, "wise")
    assert "cooking cape" in out, f"wise old man lists mastery: {out}"
    p.location = "lumbridge_castle"
    out = output(cmd_skillcape, p, "cooking")
    assert "Draynor" in out, f"skillcape needs draynor: {out}"


def test_a_cape_cannot_be_worn_below_99():
    q = Player("Noob")
    q.add("cooking cape")
    out = output(q.equip_item, "cooking cape")
    assert q.equipment["cape"] is None, f"cape blocked below 99: {out}"
