"""The item guide: every recipe it prints works, and no item is without a source."""

from __future__ import annotations

import pytest
from helpers import finish_all_quests, kitted, send

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, ROOMS
from onlyrunes.systems.records.guide import _item_guide
from onlyrunes.systems.records.quest_items import QUEST_GIVES, QUEST_NEEDS
from onlyrunes.systems.records.recipes import all_recipes

pytestmark = pytest.mark.usefixtures("in_browser")


def _room_with(key):
    return next(name for name, room in ROOMS.items() if room.get(key) is True)


PLACES = {
    "clean": None,
    "brew": None,
    "craft": None,
    "enchant": None,
    "cut": None,
    "fletch": "your_house",
    "string": None,
    "cook": _room_with("range"),
    "smelt": _room_with("furnace"),
    "smith": _room_with("anvil"),
    "tan": _room_with("tanner"),
    "spin": _room_with("spinning_wheel"),
    "mill": "windmill",
    "milk": "lumbridge_farm",
    "saw": "sawmill",
    "bless": _room_with("prayer_altar"),
    "ava": "draynor_manor",
    "imbue": "mage_arena",
}


def _place_for(verb, made, where):
    altar = made.removesuffix(" rune")
    if verb == "craftrune":
        return f"{altar}_altar" if f"{altar}_altar" in ROOMS else _room_with_altar(altar)
    return "al_kharid_square" if "furnace" in where else PLACES.get(verb) or "varrock_square"


def _room_with_altar(rune):
    return next(name for name, room in ROOMS.items() if room.get("altar") == rune)


def _try_recipe(cmd, made, needs, where):
    """Give exactly what the guide lists and type its command, until it works."""
    verb = cmd.split()[0]
    p = kitted(_place_for(verb, made, where))
    finish_all_quests(p)
    p.kill_log["kolodion"] = 1
    if verb == "fletch" and "bench" in where:
        p.house = [*p.house, "fletching bench"]
    p.inventory = {"needle": 1, "thread": 30, "chisel": 1, "knife": 1, "hammer": 1, "tinderbox": 1}
    kit = dict(p.inventory)
    text = ""
    for _ in range(40):  # burning food and bad ore are allowed
        for i, q in needs.items():
            p.inventory[i] = kit.get(i, 0) + q
        text = send(p, cmd)[0]
        if p.count(made) > kit.get(made, 0) + needs.get(made, 0):
            break
    assert p.count(made), f"{cmd} makes {made}: {text}"
    assert all(p.count(i) <= kit.get(i, 0) for i in needs if i != made), (
        f"{cmd} uses what it says: {p.inventory}"
    )


def test_every_recipe_works():
    # crops grow over time: test_farming covers them
    recipes = [r for r in all_recipes() if r[0].split()[0] != "farm"]
    for cmd, made, _n, needs, _skill, where in recipes:
        _try_recipe(cmd, made, needs, where)
    assert len(recipes) > 150, f"recipes tried: {len(recipes)}"


def test_every_item_has_a_source():
    g = {i: _item_guide(i) for i in ITEMS if i != "coins"}
    assert not [i for i in g if not g[i]["get"] + g[i]["make"]], "every item has a source"
    for table in (QUEST_NEEDS, QUEST_GIVES):
        assert all(
            q in ALL_QUESTS and all(i in ITEMS for i in items) for q, items in table.items()
        ), "quest lists name real things"


def test_what_an_item_is_used_for():
    p = Player("T")
    p.inventory["magic fang"] = 1
    t = " ".join(send(p, "use fang")[0].split())
    assert "craft trident of the swamp" in t and "trident of the seas" in t, (
        f"the fang leads to the trident: {t}"
    )
    assert "No such item" in send(p, "use flarg")[0], "unknown items are refused"
    for i in ("steel bar", "coal", "bones", "nature rune"):
        assert len(send(p, f"examine {i}")[0]) < 2500, f"short enough: {i}"


def test_nothing_comes_from_the_grand_exchange_alone():
    only = []
    for i in ITEMS:
        g = _item_guide(i) or {}
        if (
            not g.get("make")
            and all(str(x).startswith("Grand Exchange") for x in g.get("get") or [])
            and i != "coins"
        ):
            only.append(i)
    assert not only, f"every item has a first source: {only}"
