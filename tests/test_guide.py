"""The item guide: every recipe it prints really works, and nothing is missing."""

import json

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.records.guide import _item_guide
from onlyrunes.systems.records.quest_items import QUEST_GIVES, QUEST_NEEDS
from onlyrunes.systems.records.recipes import all_recipes
from onlyrunes.web.api import web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def run(p, line):
    return strip_ansi(json.loads(web_command(p, line))["text"])


def room(key, val=True):
    return next(r for r, d in ROOMS.items() if d.get(key) is True or d.get(key) == val)


def test_guide():
    PLACES = {
        "clean": None,
        "brew": None,
        "craft": None,
        "enchant": None,
        "cut": None,
        "fletch": "your_house",
        "string": None,
        "cook": room("range"),
        "smelt": room("furnace"),
        "smith": room("anvil"),
        "tan": room("tanner"),
        "spin": room("spinning_wheel"),
        "mill": "windmill",
        "milk": "lumbridge_farm",
        "saw": "sawmill",
        "bless": room("prayer_altar"),
        "ava": "draynor_manor",
    }
    # --- the guide's own command, with only what it lists, makes the item ---
    tried = 0
    for cmd, made, n, needs, _skill, where in all_recipes():
        verb = cmd.split()[0]
        if verb == "farm":
            continue  # grows over time: test_farming covers it
        p = Player("T")
        p.members = True
        for s in p.skills:
            p.skills[s] = XP_TABLE[99]
        p.quests.update({q: "complete" for q in ALL_QUESTS})
        p.location = (
            {"craftrune": made[:-5] + "_altar"}.get(verb)
            or ("al_kharid_square" if "furnace" in where else PLACES.get(verb))
            or "varrock_square"
        )
        if p.location not in ROOMS:
            p.location = next(r for r in ROOMS if ROOMS[r].get("altar") == made[:-5])
        if verb == "fletch" and "bench" in where:
            p.house = list(getattr(p, "house", [])) + ["fletching bench"]
        p.inventory = {
            "needle": 1,
            "thread": 30,
            "chisel": 1,
            "knife": 1,
            "hammer": 1,
            "tinderbox": 1,
        }
        kit = dict(p.inventory)
        text = ""
        for _ in range(40):  # burning food and bad ore are allowed
            for i, q in needs.items():
                p.inventory[i] = kit.get(i, 0) + q
            text = run(p, cmd)
            if p.count(made) > kit.get(made, 0) + needs.get(made, 0):
                break
        assert p.count(made), (f"{cmd} makes {made}", text)
        assert all(p.count(i) <= kit.get(i, 0) for i in needs if i != made), (
            f"{cmd} uses what it says",
            p.inventory,
        )
        tried += 1
    assert tried > 150, ("recipes tried", tried)
    # --- both directions, and no item without an answer ---
    g = {i: _item_guide(i) for i in ITEMS if i != "coins"}
    assert not [i for i in g if not g[i]["get"] + g[i]["make"]], "every item has a source"
    for table in (QUEST_NEEDS, QUEST_GIVES):
        assert all(
            q in ALL_QUESTS and all(i in ITEMS for i in items) for q, items in table.items()
        ), "quest lists name real things"
    p = Player("T")
    p.inventory["magic fang"] = 1
    t = " ".join(run(p, "use fang").split())
    assert "craft trident of the swamp" in t and "trident of the seas" in t, (
        "the fang leads to the trident",
        t,
    )
    assert "No such item" in run(p, "use flarg"), "unknown items are refused"
    for i in ("steel bar", "coal", "bones", "nature rune"):
        assert len(run(p, f"examine {i}")) < 2500, f"short enough: {i}"
