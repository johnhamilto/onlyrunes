"""The game's tables agree: rooms link to real rooms, drops and recipes to real items."""

from __future__ import annotations

import json

import pytest
from helpers import kitted, output, send

from onlyrunes.core.gear import ATK_TYPES, EQUIP_SLOTS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    FISH,
    HANDLERS,
    HERBS,
    ITEMS,
    MONSTERS,
    PICKPOCKET,
    POTIONS,
    RAW_TO_COOKED,
    REGIONS,
    ROCKS,
    ROOMS,
    RUNECRAFT,
    SHOPS,
    SLAYER_TARGETS,
    SMELT,
    SMITH_BARS,
    SMITH_METAL_LVL,
    SPELLS,
    TREES,
)
from onlyrunes.core.term import session
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.beta import cmd_devmax
from onlyrunes.systems.character.sheets import SKILL_COLOR, cmd_stats
from onlyrunes.systems.combat.fight import combat_action
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.raids.state import RAIDS
from onlyrunes.systems.records.examine import _examine_monster
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.fletching import FLETCH_CUT, FLETCH_STRING
from onlyrunes.systems.skills.potions import brew_needs
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import web_logo, web_welcome
from onlyrunes.web.status import web_status

START = "lumbridge_castle"
# 'raid start' leads to the first room of a raid, beating its last boss to the vault
RAID_ROOMS = tuple(room for kind in RAIDS.values() for room in (kind.first, kind.vault))
ATTACK_WORDS = {*ATK_TYPES, "melee", "dragonfire", "ranged"}
OLD_EQUIP_KEYS = {"att", "def", "ranged", "magic"}


def _unknown(names, table):
    return [name for name in names if name not in table]


# rooms


def test_exits_lead_to_real_rooms():
    broken = [
        (name, way, to)
        for name, room in ROOMS.items()
        for way, to in room.get("exits", {}).items()
        if to not in ROOMS
    ]
    assert not broken, broken


@pytest.mark.parametrize(
    ("key", "table"),
    [("monsters", MONSTERS), ("trees", TREES), ("rocks", ROCKS), ("pickpocket", PICKPOCKET)],
    ids=["monsters", "trees", "rocks", "pickpocket"],
)
def test_what_a_room_holds_exists(key, table):
    broken = {name: _unknown(room.get(key) or [], table) for name, room in ROOMS.items()}
    assert not any(broken.values()), {name: bad for name, bad in broken.items() if bad}


def test_shops_keys_and_altars_of_rooms_exist():
    for name, room in ROOMS.items():
        assert not room.get("shop") or room["shop"] in SHOPS, f"{name}: shop {room['shop']}"
        assert not room.get("key") or room["key"] in ITEMS, f"{name}: key {room['key']}"
        assert not room.get("altar") or f"{room['altar']} rune" in RUNECRAFT, f"{name}: altar"


def test_every_room_has_a_region():
    assert not _unknown(ROOMS, REGIONS)


def _reachable(links, *starts):
    seen, todo = set(starts), list(starts)
    for room in todo:
        for to in links[room]:
            if to not in seen:
                seen.add(to)
                todo.append(to)
    return seen


def test_every_room_can_be_reached_and_left():
    out = {name: set(room.get("exits", {}).values()) for name, room in ROOMS.items()}
    back = {name: {other for other in ROOMS if name in out[other]} for name in ROOMS}
    on_foot = _reachable(out, START)
    reached = on_foot | _reachable(out, *RAID_ROOMS)
    unreachable = {
        name
        for name, room in ROOMS.items()
        if name not in reached and not room.get("dig_entry") and not room.get("quest_entry")
    }
    assert not unreachable, f"unreachable from {START}: {unreachable}"
    trapped = on_foot - _reachable(back, START)
    assert not trapped, f"no way back from: {trapped}"


# monsters and items


@pytest.mark.parametrize("name", MONSTERS)
def test_a_monster_is_complete(name):
    monster = MONSTERS[name]
    assert {"hp", "attack", "defence", "max_hit", "drops"} <= set(monster)
    assert monster.get("level"), "no combat level"
    assert not _unknown([drop[0] for drop in monster["drops"]], ITEMS), "drops an unknown item"
    weakness = monster.get("weakness") or monster.get("weak")
    assert not weakness or weakness in ATK_TYPES, f"weakness {weakness}"
    assert not _unknown(monster.get("atktype") or [], ATTACK_WORDS), "attack type"


def test_equipment_is_well_formed():
    for name, item in ITEMS.items():
        worn = item.get("equip")
        if worn:
            assert not OLD_EQUIP_KEYS & set(worn), f"{name} uses old equip keys"
            assert worn.get("slot") in EQUIP_SLOTS, f"{name}: slot {worn.get('slot')}"
            assert not _unknown(worn.get("req", {}), SKILLS), f"{name}: required skill"


def _items_by_table():
    """Every table that names items, and the items it names."""
    from_rows = {"trees": TREES, "rocks": ROCKS}
    return {
        **{name: [row[0] for row in table.values()] for name, table in from_rows.items()},
        "shops": [item for stock in SHOPS.values() for item in stock],
        "fish": [row[0] for catches in FISH.values() for row in catches],
        "cooking": [
            i for raw, (done, burnt, _l) in RAW_TO_COOKED.items() for i in (raw, done, burnt)
        ],
        "smelting": [i for bar, (ores, _l, _x) in SMELT.items() for i in (bar, *ores)],
        "smithing": [f"{metal} {piece}" for metal in SMITH_METAL_LVL for piece in SMITH_BARS],
        "runecrafting": list(RUNECRAFT),
        "herbs": [i for grimy, (clean, _l, _x) in HERBS.items() for i in (grimy, clean)],
        "potions": [i for potion in POTIONS for i in (potion, *brew_needs(potion))],
        "cutting logs": [
            i for log, cuts in FLETCH_CUT.items() for i in (log, *(c[0] for c in cuts))
        ],
        "stringing bows": [i for u, (bow, _l, _x) in FLETCH_STRING.items() for i in (u, bow)],
        "spells": [rune for spell in SPELLS.values() for rune in spell.get("runes", {})],
    }


@pytest.mark.parametrize("table", _items_by_table())
def test_a_table_names_real_items(table):
    assert not _unknown(_items_by_table()[table], ITEMS)


def test_potions_boost_real_skills():
    for name, potion in POTIONS.items():
        kind, skills, _tier = potion["effect"]
        if kind == "boost":
            boosted = [skills] if isinstance(skills, str) else skills
            assert not _unknown(boosted, SKILLS), name


def test_combat_spells_have_a_maximum_hit():
    assert not [name for name, d in SPELLS.items() if d.get("type") == "combat" and "max" not in d]


# slayer, commands, skills


def test_slayer_targets_exist():
    assert not _unknown(SLAYER_TARGETS, MONSTERS)


def test_every_command_can_be_called():
    assert all(callable(handler) for handler in HANDLERS.values())


def test_every_skill_has_a_color_and_a_page():
    for skill in SKILLS:
        assert skill in SKILL_COLOR
        assert output(cmd_stats, Player("Auditor"), skill), f"stats {skill} says nothing"


# nothing crashes


@pytest.mark.parametrize("name", MONSTERS)
def test_a_monster_can_be_examined_and_fought(name):
    p = kitted()
    assert output(_examine_monster, p, name)
    p.combat = new_monster(Player(), name)
    for _ in range(400):
        if p.combat is None or p.hp <= 0:
            break
        output(combat_action, p, "attack")


@pytest.mark.parametrize("style", ["melee", "ranged", "magic"])
def test_each_style_kills_a_cow(style):
    session.beta = True
    p = Player("StyleTest")
    p.style = style
    output(cmd_devmax, p, "")
    p.combat = new_monster(Player(), "cow")
    for _ in range(60):
        if p.combat is None:
            break
        output(combat_action, p, "attack")
    assert p.combat is None, f"{style} failed to kill a cow in 60 turns"


def test_a_player_survives_a_save():
    p = Player("RoundTrip")
    p.skills["attack"] = XP_TABLE[50]
    p.kill_log = {"goblin": 3}
    p.add("coins", 999)
    p2 = deserialize(serialize(p))
    for field in ("name", "location", "skills", "inventory", "kill_log", "members"):
        assert getattr(p, field) == getattr(p2, field), field


def test_what_the_page_calls():
    p = Player("WebTester")
    assert web_logo()
    for function in (web_welcome, web_status, web_room_actions):
        assert function(p), function.__name__
    for line in ("look", "stats attack"):
        assert send(p, line)[0]
    p.combat = new_monster(Player(), "goblin")
    assert json.loads(web_status(p)).get("enemy"), "the enemy's health bar"
    assert json.loads(web_room_actions(p)), "buttons in a fight"
