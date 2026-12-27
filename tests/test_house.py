"""Tests: the twenty house upgrades."""

import contextlib
import io
import json

import pytest

from onlyrunes.core.player import Player, wears_ring
from onlyrunes.core.tables import ALL_QUESTS, HOUSE_UPGRADES, ITEMS, MONSTERS, ROOMS
from onlyrunes.core.term import XP_RATE, strip_ansi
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
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import player_from_json, player_to_json, web_command
from onlyrunes.web.suggest import web_suggest

pytestmark = pytest.mark.usefixtures("in_browser")


def cmd(p, line):
    r = json.loads(web_command(p, line))
    return " ".join(strip_ansi(r["text"]).split()), r.get("failed")


def player(lvl=99, built=(), room="your_house", **inv):
    p = Player("T")
    p.members, p.location = True, room
    for s in SKILLS:
        p.skills[s] = XP_TABLE[lvl]
    p.hp = p.max_hp
    p.house = list(built)
    p.inventory.update({k.replace("_", " "): v for k, v in inv.items()})
    return p


def test_house():
    ALL = list(HOUSE_UPGRADES)
    stock = {}
    for d in HOUSE_UPGRADES.values():
        for i, q in d[2].items():
            stock[i] = stock.get(i, 0) + q
    # --- building ---
    p = player(hammer=1)
    p.inventory.update(stock)
    bad = [n for n in ALL if cmd(p, f"build {n}")[1]]
    assert not bad and p.house == ALL and not any(p.has(i) for i in stock), (
        "all twenty can be built, for exactly what they cost",
        str(bad),
    )
    t, failed = cmd(p, "build vault")
    assert failed and p.house.count("vault") == 1, ("never charged twice", t)
    for n, d in HOUSE_UPGRADES.items():
        for s in ["construction"] + [k for k in d[1] if k != "any"]:
            q = player(hammer=1)
            q.inventory.update(stock)
            q.skills[s] = XP_TABLE[(d[0] if s == "construction" else d[1][s]) - 1]
            if not cmd(q, f"build {n}")[1] or q.house:
                assert False, f"{n} needs its {s} level"
    q = player(hammer=1)
    q.inventory.update(stock)
    for s in SKILLS[5:]:
        q.skills[s] = XP_TABLE[50]
    q.skills["construction"] = XP_TABLE[99]
    assert len([s for s in SKILLS[:5]]) == 5 and not cmd(q, "build hall of mastery")[1], (
        "mastery does not count construction"
    )
    q = player(hammer=1, room="lumbridge_castle")
    q.inventory.update(stock)
    assert cmd(q, "build vault")[1] and not q.house, "only at home"
    p = player_from_json(player_to_json(p))
    assert p.house == ALL, "saved"
    old = json.loads(player_to_json(player()))
    del old["home"], old["blessed"]
    assert not cmd(player_from_json(json.dumps(old)), "upgrades")[1], "older saves load"
    t, failed = cmd(player(1), "bathe")
    assert failed and "restoration pool" in t, "no pool, no bath"
    # --- services at home, and nowhere else ---
    p = player(
        built=ALL, coins=10**6, iron_ore=50, coal=90, guam_seed=1, harpoon=1, rune_essence=10
    )
    p.owned.add("feather")
    for line in (
        "bank",
        "ge buy feather 5",
        "smelt iron bar",
        "plant guam seed",
        "fish",
        "craftrune nature",
    ):
        assert not cmd(p, line)[1], (f"home: {line}", cmd(p, line)[0][:90])
    assert p.has("nature rune"), "rune altar makes the named rune"
    assert cmd(player(60, ["rune altar"], rune_essence=5), "craftrune death")[1], (
        "rune altar respects level"
    )
    assert all(cmd(player(coins=99), line)[1] for line in ("bank", "smelt iron bar", "fish")), (
        "someone else's empty house has none of it"
    )
    assert not ROOMS["your_house"].get("bank"), "and the world's rooms are unchanged"
    # --- travel ---
    walk, run = player(20), player(20, ["practice beams"])
    assert abs(step_energy(run) - step_energy(walk) * 0.75) < 1e-9, "beams: 25% less"
    p = player(built=["jewellery box"], room="your_house", law_rune=9, air_rune=99, fire_rune=99)
    p.run_energy = 0
    cmd(p, "travel varrock")
    assert p.location == "varrock_square" and p.count("law rune") == 9, (
        "jewellery box is free, runes included"
    )
    p.run_energy = 0
    assert not free_travel(p), "but only from home"
    # --- the small rooms ---
    p = player(built=["bird table"])
    p.actions = 5
    p.home = {"nests_at": 0, "monsters": [], "mounted": [], "fused": []}
    assert nests_ready(p) == 0, "no nest yet"
    p.actions = 10**5
    assert nests_ready(p) == NEST_CAP, "nests are capped"
    cmd(p, "nests")
    assert nests_ready(p) == 0 and p.count("bird's nest") == NEST_CAP, "and collected once"
    p = player(built=["pantry"], shark=1, cooked_shrimp=5)
    cmd(p, "feast")
    top = p.hp
    assert top == p.max_hp + 10 and not p.has("shark"), "feast: 10 over"
    assert meals_ready(p) == [], "shrimp is no feast"
    p.inventory["shark"] = 2
    cmd_eat(p, "shark")
    assert p.hp >= top, "eating never lowers extra health"
    p = player(built=["servant"], oak_logs=500, coins=1000)
    cmd(p, "servant")
    assert (
        p.count("oak plank") == 1000 // 66
        and p.count("oak logs") + p.count("oak plank") == 500
        and p.count("coins") >= 0
    ), "the servant stops when the money runs out"
    p = player(built=["restoration pool"])
    p.active_prayers = ["protect from melee"]
    base = p.prayer_drain()
    cmd(p, "bathe")
    assert abs(p.prayer_drain() - base * 0.75) < 1e-9, "pool: 25% slower"
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(10):
            victory(p, new_monster(Player(), "cow"))
    assert p.blessed == 0 and p.prayer_drain() == base, "for ten kills"
    p = player(built=["hall of mastery"])
    x = p.skills["cooking"]
    p.gain_xp("cooking", 100)
    assert p.skills["cooking"] - x == int(100 * XP_RATE * 1.05), "hall: +5%"
    # --- fletching bench ---
    p = player(built=["fletching bench"], rune_bar=2, feather=30, logs=1)
    cmd(p, "fletch rune arrows 5")
    assert p.count("rune arrow") == 15 and p.count("rune bar") == 1, (
        "arrows stop at the first shortage"
    )
    assert cmd(player(rune_bar=1, feather=15, logs=1), "fletch rune arrow")[1], "needs the bench"
    assert all(
        ITEMS[n]["value"] * d[2] <= sum(ITEMS[i]["value"] * q for i, q in ammo_mats(n).items())
        for n, d in FLETCH_AMMO.items()
    ), "ammo is never made at a profit"
    # --- dummies ---
    p = player(built=["training dummies"], rune_arrow=5)
    p.style = "ranged"
    p.equipment.update({"weapon": "magic shortbow", "ammo": "rune arrow"})
    was = player_to_json(p)
    chance, top = _hit_odds(p, new_monster(Player(), "cow"))
    assert player_to_json(p) == was and 0 < chance <= 1 and top > 0, "dummies use nothing up"
    p.equipment["weapon"] = None
    assert cmd(p, "dummy cow")[1], "dummies explain an empty hand"
    # --- trophies, dungeon, portals ---
    p = player(built=ALL, coins=10**7)
    p.quests = {q: "complete" for q in ALL_QUESTS}
    p.kill_log = {"giant mole": 24}
    assert cmd(p, "mount giant mole")[1], "24 kills: no trophy"
    p.kill_log["giant mole"] = 25
    cmd(p, "mount giant mole")
    cmd(p, "mount giant mole")
    cmd(p, "mount giant mole")
    cmd(p, "mount giant mole")
    assert p.home["mounted"] == ["giant mole"] and p.count("coins") == 10**7 - 50000, (
        "one trophy, one price"
    )
    p.kill_log.update(
        {"hellhound": 25, "cow": 99, "steel dragon": 30, "goblin": 24, "bloodveld": 60}
    )
    assert cmd(p, "dungeon giant mole")[1] and cmd(p, "dungeon goblin")[1], (
        "bosses and strangers stay out"
    )
    for m in ("hellhound", "cow", "steel dragon", "bloodveld"):
        cmd(p, f"dungeon {m}")
    assert p.home["monsters"] == ["hellhound", "cow", "steel dragon"], "three at most"
    assert "hellhound" in room_monsters(p) and "hellhound" not in ROOMS["your_house"].get(
        "monsters", []
    ), "they can be fought"
    cmd(p, "dungeon remove cow")
    assert "cow" not in room_monsters(p), "and freed"
    p.kill_log = {m: 10 for m in MONSTERS}
    p.gwd_kc = {g: 99 for g in ("bandos", "armadyl", "zamorak", "saradomin", "ancient")}
    p.inventory["giant key"] = 5
    ways = portal_rooms(p)
    for boss, (lair, _b, _w) in ways.items():
        p.location, p.combat, p.hp = "your_house", None, p.max_hp
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_portal(p, boss)
        if p.location != lair:
            assert False, (f"portal to {boss}", p.location)
    homes = {m for r in ROOMS.values() for m in r.get("monsters", []) if MONSTERS[m].get("boss")}
    assert homes <= set(ways), ("every boss with a home has a portal", str(homes - set(ways)))
    assert p.gwd_kc["bandos"] == 89 and p.count("giant key") == 4, "doors still charge"
    p.location, p.combat, p.gwd_kc = "your_house", None, {}
    cmd(p, "portal general graardor")
    assert p.location == "your_house", "no kill count: you stay home"
    p.kill_log = {"giant mole": 9}
    assert cmd(p, "portal giant mole")[1], "nine kills: no portal"
    # --- fused rings ---
    p = player(
        built=["ring workbench"], coins=10**6, berserker_ring=1, ring_of_life=1, archers_ring=1
    )
    p.inventory["ring of life"] = 1
    assert cmd(p, "fuse berserker ring with berserker ring")[1], "not a ring with itself"
    cmd(p, "fuse berserker with life")
    assert p.has("fused ring") and not p.has("berserker ring"), "rings used"
    assert cmd(p, "fuse archers with berserker")[1], "one fused ring at a time"
    cmd(p, "equip fused ring")
    p = player_from_json(player_to_json(p))
    assert p.equip_bonus("str") - ITEMS[p.equipment["weapon"]]["equip"]["str"] == 4 and wears_ring(
        p, "ring of life"
    ), "both work"
    cmd(p, "gear melee")
    assert p.equipment["ring"] == "fused ring", "gear keeps it on"
    p.hp = 3
    with contextlib.redirect_stdout(io.StringIO()):
        ring_of_life(p)
    assert p.equipment["ring"] == "berserker ring" and not p.home["fused"], (
        "a spent ring of life leaves the other"
    )
    p = player(built=["ring workbench"], coins=10**6, berserker_ring=1, archers_ring=1)
    cmd(p, "fuse berserker with archers")
    cmd(p, "equip fused ring")
    cmd(p, "unfuse")
    cmd(p, "unfuse")
    cmd(p, "fuse berserker with archers")
    cmd(p, "equip fused ring")
    cmd(p, "unfuse")
    cmd(p, "unfuse")
    cmd(p, "fuse berserker with archers")
    cmd(p, "equip fused ring")
    cmd(p, "unfuse")
    cmd(p, "unfuse")
    cmd(p, "fuse berserker with archers")
    cmd(p, "equip fused ring")
    cmd(p, "unfuse")
    cmd(p, "unfuse")
    assert (
        p.count("berserker ring") == p.count("archers ring") == 1
        and not p.has("fused ring")
        and not p.equipment["ring"]
    ), "unfuse returns each ring once"
    # --- page buttons and suggestions ---
    p = player(built=ALL, logs=5, shark=2, rune_essence=5, coins=9999)
    p.actions = 999
    p.kill_log = {"giant mole": 10}
    for e in json.loads(web_room_actions(p)):
        for act in e["actions"]:
            q = player_from_json(player_to_json(p))
            q.quests = {x: "complete" for x in ALL_QUESTS}
            q.inventory["harpoon"] = 1
            if (
                act["cmd"].split()[0]
                in (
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
                )
                and cmd(q, act["cmd"])[1]
            ):
                assert False, (f"button {act['cmd']}", cmd(q, act["cmd"])[0][:80])
    p.house.remove("vault")
    for line in (
        "build vau",
        "upgrades ",
        "portal ",
        "dummy giant m",
        "fletch rune a",
        "craftrune la",
    ):
        r = json.loads(web_suggest(p, line))
        assert r["suggest"], (f"suggestions for {line!r}", str(r))
