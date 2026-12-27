"""Every skill can be trained: its usual action gives XP, mostly from level 1."""

from __future__ import annotations

import pytest
from helpers import do, kill

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE


def _room_with(key, thing=None):
    """A room that has this; of a list, one that has this thing on it."""
    for name, room in ROOMS.items():
        if room.get(key) and (thing is None or thing in room[key]):
            return name
    raise LookupError(f"no room with {key}: {thing}")


# skill: room, level in the skill, what to carry, the command
ACTIONS = [
    ("woodcutting", _room_with("trees", "tree"), 1, {}, "chop tree"),
    ("mining", _room_with("rocks", "copper"), 1, {}, "mine copper"),
    ("fishing", _room_with("fish_tools"), 1, {}, "fish"),
    ("farming", "lumbridge_farm", 1, {"potato seed": 2}, "plant potato seed"),
    ("cooking", "lumbridge_castle", 1, {"raw shrimp": 12}, "cook raw shrimp 12"),
    ("firemaking", "lumbridge_forest", 1, {"logs": 5, "tinderbox": 1}, "light logs"),
    ("smithing", "al_kharid_square", 1, {"copper ore": 2, "tin ore": 2}, "smelt bronze bar"),
    ("smithing", "varrock_west_bank", 5, {"bronze bar": 3, "hammer": 1}, "smith bronze dagger"),
    ("crafting", "lumbridge_castle", 1, {"flax": 3}, "spin flax"),
    ("herblore", "lumbridge_castle", 1, {"grimy guam": 3}, "clean grimy guam"),
    ("fletching", "lumbridge_castle", 1, {"knife": 1, "logs": 3}, "fletch shortbow (u)"),
    ("runecrafting", "air_altar", 1, {"rune essence": 5}, "craftrune air"),
    ("construction", "your_house", 1, {"plank": 6, "saw": 1, "hammer": 1}, "build crude chair"),
    ("agility", "agility_course", 1, {}, "agility"),
    ("thieving", "varrock_square", 1, {}, "pickpocket man"),
    ("prayer", "lumbridge_castle", 1, {"bones": 3}, "bury bones"),
]
MELEE_FOCUS = ("attack", "strength", "defence")
# these have a test of their own below
OTHERS = {*MELEE_FOCUS, "hitpoints", "hunter", "ranged", "magic", "slayer"}


def _beginner(room, items=None, **levels):
    p = Player("Beginner")
    p.members, p.location = True, room
    for skill, level in levels.items():
        p.skills[skill] = XP_TABLE[level]
    for item, count in (items or {}).items():
        p.add(item, count)
    p.hp = p.max_hp
    return p


@pytest.mark.parametrize(
    ("skill", "room", "level", "items", "command"), ACTIONS, ids=[a[-1] for a in ACTIONS]
)
def test_the_usual_action_gives_xp(skill, room, level, items, command):
    p = _beginner(room, items, **{skill: level})
    before = p.skills[skill]
    for _ in range(40):  # gathering takes luck
        do(p, command)
        if p.skills[skill] > before:
            break
    assert p.skills[skill] > before, f"{skill} trains ({command})"


def test_hunter():
    p = _beginner("feldip_hills", {"bird snare": 2})
    do(p, "settrap crimson swift")
    for _ in range(40):
        do(p, "look")
        do(p, "checktraps")
    assert p.skills["hunter"] > 0, "hunter trains (trap crimson swift)"


@pytest.mark.parametrize("skill", MELEE_FOCUS)
def test_melee(skill):
    p = _beginner("cow_field", attack=20, strength=20, defence=20)
    before = dict(p.skills)
    do(p, f"train {skill}")
    kill(p, "cow")
    assert p.skills[skill] > before[skill], f"{skill} trains (melee)"
    assert p.skills["hitpoints"] > before["hitpoints"], "hitpoints trains (combat)"


def test_ranged():
    p = _beginner("cow_field", {"shortbow": 1, "bronze arrow": 100}, ranged=20)
    for command in ("equip shortbow", "equip bronze arrow", "style ranged"):
        do(p, command)
    kill(p, "cow")
    assert p.skills["ranged"] > XP_TABLE[20], "ranged trains"


def test_magic():
    p = _beginner("cow_field", {"air rune": 60, "mind rune": 60}, magic=20)
    do(p, "autocast wind strike")
    kill(p, "cow", limit=50)
    assert p.skills["magic"] > XP_TABLE[20], "magic trains (autocast)"


def test_slayer():
    p = _beginner("edgeville", attack=60, strength=60, defence=60, slayer=10)
    do(p, "talk vannaka")
    monster = p.slayer_task["monster"]
    p.location = _room_with("monsters", monster)
    for _ in range(8):
        kill(p, monster)
    assert p.skills["slayer"] > XP_TABLE[10], f"slayer trains (on-task kill): {monster}"


def test_no_skill_is_left_out():
    missing = set(SKILLS) - {action[0] for action in ACTIONS} - OTHERS
    assert not missing, f"all 23 skills exercised: {missing}"
