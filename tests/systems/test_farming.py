"""Farming in the terminal: planting, growing as you act, harvesting."""

from __future__ import annotations

import json
import random

from helpers import do, kitted, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS
from onlyrunes.core.xp import MEMBERS_SKILLS, SKILLS
from onlyrunes.systems.economy.shops import cmd_shop
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.farming import SEEDS, cmd_farm
from onlyrunes.systems.skills.patches import cmd_harvest, cmd_plant
from onlyrunes.systems.skills.skillcapes import cmd_skillcape
from onlyrunes.systems.skills.thieving import cmd_steal
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions


def _farmer(room, level=99, **items):
    p = kitted(room, level, **items)
    p.actions = 0
    return p


def test_the_skill_exists():
    assert "farming" in SKILLS and len(SKILLS) >= 21, "farming registered"
    assert "farming" in MEMBERS_SKILLS, "farming is members"
    assert "farming cape" in ITEMS, "farming cape exists"


def test_who_may_plant_what():
    p = Player("Tester")
    p.members, p.location = True, "lumbridge_farm"
    q = Player("F2P")
    q.location = "lumbridge_farm"
    out = output(cmd_plant, q, "potato")
    assert "members skill" in out, f"farming members-gated: {out}"

    out = output(cmd_plant, p, "potato")
    assert "no potato seed" in out, f"plant needs the seed: {out}"
    p.add("potato seed", 2)
    p.add("ranarr seed")
    p.location = "falador_park"  # has a herb patch
    out = output(cmd_plant, p, "ranarr")
    assert "level 32" in out, f"level gate: {out}"


def test_from_seed_to_harvest():
    p = Player("Tester")
    p.members, p.location = True, "lumbridge_farm"
    p.add("potato seed", 2)
    out = output(cmd_plant, p, "potato")
    assert "sow the potato seed" in out and p.farm, f"planted: {out}"
    assert p.count("potato seed") == 1, "seed consumed"
    assert p.skills["farming"] > 0, "plant xp granted"
    out = output(cmd_plant, p, "potato")
    assert "already grows" in out, f"occupied patch refused: {out}"
    out = output(cmd_harvest, p, "")
    assert "isn't ready" in out, f"not ready yet: {out}"

    for _ in range(31):  # the world turns
        do(p, "look")
    out = output(cmd_look, p, "")
    assert "READY" in out, f"look shows READY: {out}"
    random.seed(1)
    xp0 = p.skills["farming"]
    out = output(cmd_harvest, p, "")
    assert p.count("potato") >= 3, f"harvest yields potatoes: {out}"
    assert p.skills["farming"] > xp0, "harvest xp"
    assert not p.farm, "patch cleared"
    assert p.crops >= 3, "crops counted"


def test_the_overview_lists_every_patch():
    p = _farmer("falador_park", 40, guam_seed=1, cabbage_seed=1)
    output(cmd_plant, p, "guam")
    p.location = "catherby"
    output(cmd_plant, p, "cabbage")
    out = output(cmd_farm, p, "")
    assert "Falador Park" in out and "Catherby" in out, f"farm lists all patches: {out}"
    assert "actions to go" in out, f"farm shows countdown: {out}"

    # herb patch product feeds herblore
    for _ in range(46):
        do(p, "look")
    p.location = "falador_park"
    random.seed(2)
    output(cmd_harvest, p, "herb")
    assert p.has("grimy guam"), "herb patch gives grimy guam"


def test_seeds_can_be_stolen_bought_and_dropped():
    p = _farmer("draynor_village", 40)
    random.seed(3)
    got = False
    for _ in range(30):
        output(cmd_steal, p, "seed")
        if any(p.has(s) for s in SEEDS if s != "potato seed"):
            got = True
            break
    assert got, "seed stall yields seeds"
    p.location = "falador_park"
    out = output(cmd_shop, p, "")
    assert "potato seed" in out, f"farming shop stocked: {out}"

    # monster seed drops registered
    assert any(d[0] == "potato seed" for d in MONSTERS["goblin"]["drops"]), "goblins drop seeds"


def test_the_page_and_the_save_know_the_patch():
    p = _farmer("falador_park", 40, onion_seed=1)
    p.crops = 3
    output(cmd_plant, p, "onion")
    chips = json.loads(web_room_actions(p))
    names = " ".join(f"{c['name']} {c['note']}" for c in chips)
    assert "onion" in names, f"web patch chips: {names}"
    p2 = deserialize(serialize(p))
    assert p2.farm == p.farm and p2.actions == p.actions and p2.crops == p.crops, "farm serialized"
    old = deserialize(
        {k: v for k, v in serialize(p).items() if k not in ("farm", "actions", "crops")}
    )
    assert old.farm == {} and old.lvl("farming") >= 1, "old saves default clean"


def test_the_cape():
    p = _farmer("draynor_village", coins=99000)
    output(cmd_skillcape, p, "farming")
    assert p.has("farming cape"), "farming cape purchasable"
