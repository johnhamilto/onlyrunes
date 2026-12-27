"""Recipe for Disaster: 40 quest points, a banquet of four, and the best gloves."""

from __future__ import annotations

import random

from helpers import (
    damage_dealt,
    do,
    finish_all_quests,
    flat,
    kill,
    kitted,
    swordsman,
    training_target,
    wear,
)

from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def _hero():
    p = swordsman()
    finish_all_quests(p)
    p.quests.pop("recipe_for_disaster")
    return p


def test_the_quest_needs_40_points():
    novice = swordsman()
    novice.location = "lumbridge_castle"
    out = do(novice, "talk gypsy")
    assert (
        quest_stage(novice, "recipe_for_disaster") == "not_started"
        and "forty quest points" in flat(out).lower()
    ), f"gate refuses under 40 QP: {flat(out)[:180]}"
    out = do(novice, "go banquet")
    assert novice.location == "lumbridge_castle" and "Recipe for Disaster" in flat(out), (
        f"the banquet is sealed: {flat(out)[:160]}"
    )


def test_the_quest():
    p = _hero()
    assert quest_points(p) >= 40, f"hero holds 40+ QP: {quest_points(p)}"
    p.location = "lumbridge_castle"
    out = do(p, "talk gypsy")
    assert quest_stage(p, "recipe_for_disaster") == "agrith", (
        f"Gypsy Aris starts the quest: {out[:200]}"
    )

    # courses arrive one at a time
    mons = room_monsters(p, "banquet_hall")
    assert (
        mons.count("agrith-na-na") == 1 and "flambeed" not in mons and "culinaromancer" not in mons
    ), f"only the first course is served: {mons}"
    do(p, "go banquet")
    assert p.location == "banquet_hall", "the frozen banquet admits the quester"
    won = kill(p, "agrith-na-na")
    assert won and quest_stage(p, "recipe_for_disaster") == "flambeed", (
        "Agrith-Na-Na falls, Flambeed is served"
    )
    assert "flambeed" in room_monsters(p, "banquet_hall") and "agrith-na-na" not in room_monsters(
        p, "banquet_hall"
    ), "the next course replaces the last"
    p.add("bucket of water")
    won = kill(p, "flambeed")
    assert (
        won and quest_stage(p, "recipe_for_disaster") == "karamel" and p.has("cooking gauntlets")
    ), "Flambeed gutters out, gauntlets found"
    p.location = "banquet_hall"
    won = kill(p, "karamel")
    assert won and quest_stage(p, "recipe_for_disaster") == "culinaromancer", (
        "Karamel shatters, the chef steps through"
    )
    ck0 = p.skills["cooking"]
    won = kill(p, "culinaromancer")
    assert won and quest_stage(p, "recipe_for_disaster") == "complete", (
        "the Culinaromancer falls, quest complete"
    )
    assert p.has("barrows gloves") and p.skills["cooking"] - ck0 >= 25000, (
        "barrows gloves + xp granted"
    )
    assert room_monsters(p, "banquet_hall") == [], "the hall stands empty at last"
    check_achievements(p)
    assert "gloved" in p.achievements, "Gloved achievement"

    # barrows gloves are the new best-in-slot
    do(p, "equip barrows gloves")
    assert p.equipment.get("gloves") == "barrows gloves", "barrows gloves equip"


def test_water_keeps_your_blade_cool_against_flambeed():
    dry, wet = swordsman(), swordsman()
    wet.add("bucket of water")
    dmg_dry = damage_dealt(dry, training_target("flambeed"))
    dmg_wet = damage_dealt(wet, training_target("flambeed"))
    assert dmg_wet > dmg_dry * 1.5, (
        f"a bucket of water keeps your blade cool: wet {dmg_wet} vs dry {dmg_dry}"
    )


def _burnt(gloves):
    """Of 200 raw swordfish, cooked at a level that often burns them."""
    chef = kitted("lumbridge_castle", 52, raw_swordfish=200)
    if gloves:
        wear(chef, gloves)
    random.seed(8)
    for _ in range(8):
        do(chef, "cook raw swordfish 25")
    return chef.count("burnt swordfish")


def test_cooking_gauntlets_burn_less():
    bare_burns, glove_burns = _burnt(None), _burnt("cooking gauntlets")
    assert glove_burns < bare_burns, (
        f"cooking gauntlets burn less food: gloves {glove_burns} vs bare {bare_burns}"
    )


def test_barrows_gloves_are_the_strongest():
    best = max(
        (
            (i, d["equip"].get("str", 0))
            for i, d in ITEMS.items()
            if d.get("equip", {}).get("slot") == "gloves"
        ),
        key=lambda t: t[1],
    )
    assert best[0] == "barrows gloves", f"barrows gloves are the strongest gloves: {best}"
