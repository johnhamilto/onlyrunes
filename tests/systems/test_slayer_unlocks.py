"""What slayer points unlock: auto gear, prayers, potions, and the slayer ring."""

from __future__ import annotations

import collections
import random

import pytest
from helpers import kitted, output, play_out, player

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS
from onlyrunes.systems.character.equipment import cmd_equip
from onlyrunes.systems.combat.auto_gear import _two_handed, auto_kit
from onlyrunes.systems.combat.boss_access import SLAYER_UNLOCKS
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.skills.slayer_trips import _reachable, door_open
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_buying():
    p = kitted("edgeville")
    p.slayer_points = 100
    t, bad = play_out(p, "slayerbuy auto")
    assert bad and p.slayer_points == 100, f"an unclear name buys nothing: {t}"
    play_out(p, "slayerbuy auto boss")
    assert p.slayer_points == 40 and p.unlocks == ["auto boss"], "buying an unlock"
    play_out(p, "slayerbuy auto boss")
    assert p.slayer_points == 40, "never charged twice"
    play_out(p, "slayerbuy slayer ring")
    assert p.slayer_points == 40 and "slayer ring" not in p.unlocks, "too few points"
    t, bad = play_out(p, "slayerbuy mirror")
    assert p.has("mirror shield") and p.slayer_points == 25, f"old rewards still sell: {t}"
    assert play_out(p, "task go")[1], "task go needs the ring"
    p.unlocks = list(SLAYER_UNLOCKS)
    play_out(p, "auto gear off")
    q = player_from_json(player_to_json(p))
    assert q.unlocks == p.unlocks and q.auto_off == ["auto gear"], "unlocks and switches are saved"
    assert not play_out(p, "auto")[1], "the list is not a failure"


def test_the_slayer_ring():
    p = kitted("edgeville")
    p.unlocks = list(SLAYER_UNLOCKS)
    t, bad = play_out(p, "task new")
    assert p.slayer_task and not bad, f"task new works anywhere: {t}"
    t, bad = play_out(p, "task new")
    assert bad and "still on the hunt" in t, "task new keeps an unfinished task"
    p.slayer_task = SlayerTask(monster="cow", amount=5, remaining=3)
    t, bad = play_out(p, "task go")
    assert p.location == "cow_field" and not bad, f"task go: {t}"
    assert not play_out(p, "task go")[1], "task go when there is not a failure"
    t, _ = play_out(p, "fight task all")
    assert "Defeated 3 cow" in t and "TASK COMPLETE" in t, (
        f"fight task stops with the task: {t[-500:]}"
    )
    p.slayer_task = SlayerTask(monster="bloodveld", amount=5, remaining=5)
    fees = _reachable(p)
    assert all(door_open(p, r) for r in fees if r != "lumbridge_castle"), "quest doors stay shut"
    assert "graardor_arena" not in fees, "kill-count doors stay shut"


GEAR = (
    "dragon hunter lance",
    "anti-dragon shield",
    "mirror shield",
    "slayer helmet",
    "earmuffs",
    "zamorakian spear",
    "dragon scimitar",
    "rune kiteshield",
)


@pytest.fixture
def armoury():
    """Someone who carries gear for every foe, dressed in a scimitar and shield."""
    p = player("cow_field", 85)
    p.unlocks = ["auto gear"]
    for item in GEAR:
        p.add(item)
    for item in ("dragon scimitar", "rune kiteshield"):
        output(cmd_equip, p, item)
    return p


def _dress_for(p, foe):
    output(auto_kit, p, new_monster(Player(), foe))


def _belongings(p):
    worn = [item for item in p.equipment.values() if item]
    return collections.Counter(p.inventory) + collections.Counter(worn)


def test_gear_for_each_foe(armoury):
    p = armoury
    _dress_for(p, "steel dragon")
    assert (
        p.equipment["weapon"] == "dragon hunter lance"
        and p.equipment["shield"] == "anti-dragon shield"
        and p.attack_type == "stab"
    ), "dragon kit"
    _dress_for(p, "basilisk")
    assert (
        p.equipment["shield"] == "mirror shield" and p.equipment["weapon"] == "dragon scimitar"
    ), "basilisk kit"


def test_swapping_never_loses_or_copies_an_item(armoury):
    p, had = armoury, _belongings(armoury)
    mine = (dict(p.equipment), p.attack_type)
    random.seed(4)
    for _ in range(300):
        foe = random.choice(list(MONSTERS))
        p.style = random.choice(["melee", "ranged", "magic"])
        p.slayer_task = random.choice([None, SlayerTask(monster=foe, amount=5, remaining=5)])
        _dress_for(p, foe)
        assert _belongings(p) == had, f"swap for {foe}: {p.equipment}"
        assert not (_two_handed(p.equipment["weapon"]) and p.equipment["shield"]), foe
        if random.random() < 0.1:
            p = player_from_json(player_to_json(p))
    p.style, p.slayer_task = "melee", None
    _dress_for(p, "cow")
    assert (dict(p.equipment), p.attack_type) == mine, f"your own outfit comes back: {p.equipment}"


def _hellhound_hunter(*unlocks):
    where = next(r for r in ROOMS if "hellhound" in ROOMS[r].get("monsters", []))
    q = kitted(where, 70, lobster=50, super_strength=3, prayer_potion=9)
    q.unlocks = list(unlocks)
    return q


def test_nothing_is_drunk_without_the_unlock():
    p = _hellhound_hunter("auto boss")
    play_out(p, "fight hellhound 5")
    assert p.count("super strength") == 3, "nothing is drunk without the unlock"


def test_auto_prayer_and_potions():
    q = _hellhound_hunter("auto prayer", "auto potions")
    q.active_prayers = ["rock skin"]
    points = q.prayer_points
    play_out(q, "fight hellhound 3")
    assert q.prayer_points < points and q.count("super strength") == 2, "prayed and boosted"
    assert q.active_prayers == ["rock skin"], f"your prayers come back: {q.active_prayers}"
