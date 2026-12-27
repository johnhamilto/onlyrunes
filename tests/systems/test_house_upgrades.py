"""The twenty house upgrades: their price, and what each one does."""

from __future__ import annotations

import collections
import json

import pytest
from helpers import attempt, buttons, finish_all_quests, player, quietly

from onlyrunes.core.player import Player, wears_ring
from onlyrunes.core.tables import HOUSE_UPGRADES, ITEMS, MONSTERS, ROOMS
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import ring_of_life
from onlyrunes.systems.combat.victory import victory
from onlyrunes.systems.house.comforts import meals_ready
from onlyrunes.systems.house.dungeon import _hit_odds
from onlyrunes.systems.house.portal import cmd_portal, portal_rooms
from onlyrunes.systems.house.upgrades import NEST_CAP
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.fletching import FLETCH_AMMO, ammo_mats
from onlyrunes.systems.skills.nests import nests_ready
from onlyrunes.systems.world.energy import free_travel, step_energy
from onlyrunes.web.api import player_from_json, player_to_json
from onlyrunes.web.suggest import web_suggest

pytestmark = pytest.mark.usefixtures("in_browser")

ALL = list(HOUSE_UPGRADES)


def _materials():
    total = collections.Counter()
    for upgrade in HOUSE_UPGRADES.values():
        total.update(upgrade[2])
    return total


def _builder():
    p = player("your_house", hammer=1)
    p.inventory.update(_materials())
    return p


def _at_home(built=(), level=99, **items):
    p = player("your_house", level, **items)
    p.house = list(built)
    return p


def test_all_can_be_built_once():
    p, stock = _builder(), _materials()
    bad = [n for n in ALL if attempt(p, f"build {n}")[1]]
    assert not bad and p.house == ALL and not any(p.has(i) for i in stock), (
        f"all twenty can be built, for exactly what they cost: {bad}"
    )
    t, failed = attempt(p, "build vault")
    assert failed and p.house.count("vault") == 1, f"never charged twice: {t}"
    p = player_from_json(player_to_json(p))
    assert p.house == ALL, "saved"


@pytest.mark.parametrize("name", ALL)
def test_an_upgrade_needs_its_levels(name):
    level, others = HOUSE_UPGRADES[name][:2]
    needs = {"construction": level} | {s: n for s, n in others.items() if s != "any"}
    for skill, needed in needs.items():
        q = _builder()
        q.skills[skill] = XP_TABLE[needed - 1]
        assert attempt(q, f"build {name}")[1] and not q.house, f"{name} needs its {skill} level"


def test_mastery_needs_other_skills_too():
    q = _builder()
    for s in SKILLS[5:]:
        q.skills[s] = XP_TABLE[50]
    q.skills["construction"] = XP_TABLE[99]
    assert not attempt(q, "build hall of mastery")[1], "mastery does not count construction"


def test_only_at_home():
    q = _builder()
    q.location = "lumbridge_castle"
    assert attempt(q, "build vault")[1] and not q.house, "only at home"


def test_older_saves_load():
    old = json.loads(player_to_json(_at_home()))
    del old["home"], old["blessed"]
    assert not attempt(player_from_json(json.dumps(old)), "upgrades")[1], "older saves load"
    t, failed = attempt(_at_home(level=1), "bathe")
    assert failed and "restoration pool" in t, "no pool, no bath"


def test_services_at_home_and_nowhere_else():
    p = _at_home(ALL, coins=10**6, iron_ore=50, coal=90, guam_seed=1, harpoon=1, rune_essence=10)
    p.owned.add("feather")
    for line in (
        "bank",
        "ge buy feather 5",
        "smelt iron bar",
        "plant guam seed",
        "fish",
        "craftrune nature",
    ):
        assert not attempt(p, line)[1], f"home: {line}: {attempt(p, line)[0][:90]}"
    assert p.has("nature rune"), "rune altar makes the named rune"
    assert attempt(_at_home(["rune altar"], 60, rune_essence=5), "craftrune death")[1], (
        "rune altar respects level"
    )
    assert all(
        attempt(_at_home(coins=99), line)[1] for line in ("bank", "smelt iron bar", "fish")
    ), "someone else's empty house has none of it"
    assert not ROOMS["your_house"].get("bank"), "and the world's rooms are unchanged"


def test_travel():
    walk, run = _at_home(level=20), _at_home(["practice beams"], 20)
    assert abs(step_energy(run) - step_energy(walk) * 0.75) < 1e-9, "beams: 25% less"
    p = _at_home(["jewellery box"], law_rune=9, air_rune=99, fire_rune=99)
    p.run_energy = 0
    attempt(p, "travel varrock")
    assert p.location == "varrock_square" and p.count("law rune") == 9, (
        "jewellery box is free, runes included"
    )
    p.run_energy = 0
    assert not free_travel(p), "but only from home"


def test_the_bird_table():
    p = _at_home(["bird table"])
    p.actions = 5
    p.home = {"nests_at": 0, "monsters": [], "mounted": [], "fused": []}
    assert nests_ready(p) == 0, "no nest yet"
    p.actions = 10**5
    assert nests_ready(p) == NEST_CAP, "nests are capped"
    attempt(p, "nests")
    assert nests_ready(p) == 0 and p.count("bird's nest") == NEST_CAP, "and collected once"


def test_the_pantry():
    p = _at_home(["pantry"], shark=1, cooked_shrimp=5)
    attempt(p, "feast")
    top = p.hp
    assert top == p.max_hp + 10 and not p.has("shark"), "feast: 10 over"
    assert meals_ready(p) == [], "shrimp is no feast"
    p.inventory["shark"] = 2
    cmd_eat(p, "shark")
    assert p.hp >= top, "eating never lowers extra health"


def test_the_servant():
    p = _at_home(["servant"], oak_logs=500, coins=1000)
    attempt(p, "servant")
    assert (
        p.count("oak plank") == 1000 // 66
        and p.count("oak logs") + p.count("oak plank") == 500
        and p.count("coins") >= 0
    ), "the servant stops when the money runs out"


def test_the_restoration_pool():
    p = _at_home(["restoration pool"])
    p.active_prayers = ["protect from melee"]
    base = p.prayer_drain()
    attempt(p, "bathe")
    assert abs(p.prayer_drain() - base * 0.75) < 1e-9, "pool: 25% slower"
    for _ in range(10):
        quietly(victory, p, new_monster(Player(), "cow"))
    assert p.blessed == 0 and p.prayer_drain() == base, "for ten kills"


def test_the_hall_of_mastery():
    p = _at_home(["hall of mastery"])
    x = p.skills["cooking"]
    p.gain_xp("cooking", 100)
    assert p.skills["cooking"] - x == int(100 * XP_RATE * 1.05), "hall: +5%"


def test_the_fletching_bench():
    p = _at_home(["fletching bench"], rune_bar=2, feather=30, logs=1)
    attempt(p, "fletch rune arrows 5")
    assert p.count("rune arrow") == 15 and p.count("rune bar") == 1, (
        "arrows stop at the first shortage"
    )
    assert attempt(_at_home(rune_bar=1, feather=15, logs=1), "fletch rune arrow")[1], (
        "needs the bench"
    )
    assert all(
        ITEMS[n]["value"] * d[2] <= sum(ITEMS[i]["value"] * q for i, q in ammo_mats(n).items())
        for n, d in FLETCH_AMMO.items()
    ), "ammo is never made at a profit"


def test_the_training_dummies():
    p = _at_home(["training dummies"], rune_arrow=5)
    p.style = "ranged"
    p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow"})
    was = player_to_json(p)
    chance, top = _hit_odds(p, new_monster(Player(), "cow"))
    assert player_to_json(p) == was and 0 < chance <= 1 and top > 0, "dummies use nothing up"
    p.equipment["weapon"] = None
    assert attempt(p, "dummy cow")[1], "dummies explain an empty hand"


def _host(kills=None, **items):
    p = _at_home(ALL, coins=10**7, **items)
    finish_all_quests(p)
    p.kill_log = kills or {}
    return p


def test_trophies():
    p = _host({"giant mole": 24})
    assert attempt(p, "mount giant mole")[1], "24 kills: no trophy"
    p.kill_log["giant mole"] = 25
    attempt(p, "mount giant mole")
    attempt(p, "mount giant mole")
    assert p.home["mounted"] == ["giant mole"] and p.count("coins") == 10**7 - 50000, (
        "one trophy, one price"
    )


def test_the_dungeon():
    p = _host({"giant mole": 25})
    p.kill_log.update(
        {"hellhound": 25, "cow": 99, "steel dragon": 30, "goblin": 24, "bloodveld": 60}
    )
    assert attempt(p, "dungeon giant mole")[1] and attempt(p, "dungeon goblin")[1], (
        "bosses and strangers stay out"
    )
    for m in ("hellhound", "cow", "steel dragon", "bloodveld"):
        attempt(p, f"dungeon {m}")
    assert p.home["monsters"] == ["hellhound", "cow", "steel dragon"], "three at most"
    assert "hellhound" in room_monsters(p) and "hellhound" not in ROOMS["your_house"].get(
        "monsters", []
    ), "they can be fought"
    attempt(p, "dungeon remove cow")
    assert "cow" not in room_monsters(p), "and freed"


def test_a_portal_to_every_boss():
    p = _host(giant_key=5)
    p.kill_log = {m: 10 for m in MONSTERS}
    p.gwd_kc = {g: 99 for g in ("bandos", "armadyl", "zamorak", "saradomin", "ancient")}
    ways = portal_rooms(p)
    for boss, (lair, *_rest) in ways.items():
        p.location, p.combat, p.hp = "your_house", None, p.max_hp
        quietly(cmd_portal, p, boss)
        assert p.location == lair, f"portal to {boss}: {p.location}"
    homes = {m for r in ROOMS.values() for m in r.get("monsters", []) if MONSTERS[m].get("boss")}
    assert homes <= set(ways), f"every boss with a home has a portal: {homes - set(ways)}"
    assert p.gwd_kc["bandos"] == 89 and p.count("giant key") == 4, "doors still charge"
    p.location, p.combat, p.gwd_kc = "your_house", None, {}
    attempt(p, "portal general graardor")
    assert p.location == "your_house", "no kill count: you stay home"
    p.kill_log = {"giant mole": 9}
    assert attempt(p, "portal giant mole")[1], "nine kills: no portal"


def test_a_fused_ring_does_the_work_of_two():
    p = _at_home(["ring workbench"], coins=10**6, berserker_ring=1, ring_of_life=1, archers_ring=1)
    p.equipment["weapon"] = "bronze sword"
    assert attempt(p, "fuse berserker ring with berserker ring")[1], "not a ring with itself"
    attempt(p, "fuse berserker with life")
    assert p.has("fused ring") and not p.has("berserker ring"), "rings used"
    assert attempt(p, "fuse archers with berserker")[1], "one fused ring at a time"
    attempt(p, "equip fused ring")
    p = player_from_json(player_to_json(p))
    assert p.equip_bonus("str") - ITEMS[p.equipment["weapon"]]["equip"]["str"] == 4 and wears_ring(
        p, "ring of life"
    ), "both work"
    attempt(p, "gear melee")
    assert p.equipment["ring"] == "fused ring", "gear keeps it on"
    p.hp = 3
    quietly(ring_of_life, p)
    assert p.equipment["ring"] == "berserker ring" and not p.home["fused"], (
        "a spent ring of life leaves the other"
    )


def test_unfusing_returns_both_rings():
    p = _at_home(["ring workbench"], coins=10**6, berserker_ring=1, archers_ring=1)
    attempt(p, "fuse berserker with archers")
    attempt(p, "equip fused ring")
    attempt(p, "unfuse")
    attempt(p, "unfuse")
    assert (
        p.count("berserker ring") == p.count("archers ring") == 1
        and not p.has("fused ring")
        and not p.equipment["ring"]
    ), "unfuse returns each ring once"


def test_every_button_works():
    p = _host({"giant mole": 10}, logs=5, shark=2, rune_essence=5, harpoon=1)
    p.actions = 999
    verbs = [
        "nests",
        "bathe",
        "feast",
        "servant",
        "craftrune",
        "upgrades",
        "portal",
        "bank",
        "ge",
        "build",
    ]
    for command in buttons(p):
        if command.split()[0] in verbs:
            text, failed = attempt(player_from_json(player_to_json(p)), command)
            assert not failed, f"button {command}: {text[:80]}"


def test_suggestions():
    p = _at_home([name for name in ALL if name != "vault"], logs=5, rune_essence=5)
    p.kill_log = {"giant mole": 10}
    for line in (
        "build vau",
        "upgrades ",
        "portal ",
        "dummy giant m",
        "fletch rune a",
        "craftrune la",
    ):
        r = json.loads(web_suggest(p, line))
        assert r["suggest"], f"suggestions for {line!r}: {r}"
