"""The words of a room: everything that can be done there can be reached by tapping one."""

from __future__ import annotations

import json
import re

import pytest
from helpers import player

from onlyrunes.core.buttons import Group, buttons_here
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.web.api import web_command, web_offers
from onlyrunes.web.room import weave

LINK = re.compile("\ue003([^\ue004]*)\ue004([^\ue004]*)\ue004([^\ue005]*)\ue005")


pytestmark = pytest.mark.usefixtures("in_browser")


def _links(room: str) -> dict[str, str]:
    """what each link of the room's text leads to -> its words"""
    text = json.loads(web_command(player(room, 70), "look"))["text"]
    return {target: words for _kind, target, words in LINK.findall(text)}


def test_everything_in_every_room_can_be_tapped():
    missing = []
    for room, facts in ROOMS.items():
        links, groups = _links(room), buttons_here(player(room, 70))
        wanted = [f"here:{g.name}" for g in groups] + [f"way:{way}" for way in facts["exits"]]
        missing += [f"{room}: {target}" for target in wanted if target not in links]
        missing += [f"{room}: {g.name} does nothing" for g in groups if not g.buttons]
    assert not missing, missing


def _woven(desc: str, *groups: Group) -> tuple[str, list[str]]:
    text, left = weave(desc, list(groups), {"east": "x", "temple": "y"})
    return LINK.sub(r"[\2|\3]", text), [g.name for g in left]


def test_a_description_links_what_it_names():
    trees = Group("oak trees", "thing", ["chop oak"], words=("oak", "oaks", "trees"))
    guard = Group("guard", "npc", ["fight guard"])
    text, left = _woven("Guards watch the oaks.", trees, guard)
    assert text == "[here:guard|Guards] watch the [here:oak trees|oaks]."
    assert not left


def test_a_word_is_used_once_and_only_whole():
    man, woman = Group("man", "npc", ["x"]), Group("woman", "npc", ["y"])
    text, left = _woven("A woman and a manor.", man, woman)
    assert text == "A [here:woman|woman] and a manor."
    assert left == ["man"], "'manor' and 'woman' are not a man"


def test_hints_that_a_link_replaces_are_left_out():
    text, _left = _woven("An altar ('pray recharge').", Group("altar", "thing", ["pray recharge"]))
    assert text == "An [here:altar|altar]."
    text, _left = _woven("A mound ('dig' it).")
    assert "'dig'" in text, "a command with no link stays"


def test_the_state_of_a_thing_follows_its_name():
    patch = Group("herb patch", "thing", ["farm herb"], note="ready")
    assert _woven("A herb patch.", patch)[0] == "A [here:herb patch|herb patch] (ready)."


def test_a_terminal_sees_no_marks():
    assert strip_ansi("\ue003npc\ue004here:cow\ue004a cow\ue005 \ue000x") == "a cow x"


@pytest.mark.parametrize(
    ("place", "item", "first"),
    [
        ("lumbridge_castle", "bread", "eat bread"),
        ("lumbridge_castle", "bronze sword", "equip bronze sword"),
        ("varrock_square", "staff of air", "buy staff of air"),
        ("lumbridge_castle", "coal", "examine coal"),
    ],
)
def test_an_item_offers_what_fits(place, item, first):
    p = player(place, 40)
    if item not in ("staff of air", "coal"):
        p.add(item, 2)
    offers = [offer["cmd"] for offer in json.loads(web_offers(p, item))]
    assert offers[0] == first
    assert offers[-1] == f"examine {item}"


def test_a_fight_only_offers_food_and_drink():
    p = player("cow_field", 40)
    p.add("bread")
    web_command(p, "fight cow")
    offers = [offer["cmd"] for offer in json.loads(web_offers(p, "bread"))]
    assert offers == ["eat bread", "examine bread"]


def test_an_unknown_item_offers_nothing():
    assert web_offers(player("cow_field", 40), "moon") == "[]"


def _map(room: str, mode: str = "compass") -> list[str]:
    p = player(room, 70)
    p.automap = mode
    text = strip_ansi(json.loads(web_command(p, "look"))["text"].replace("\ue001", "MAP "))
    return [line for line in text.splitlines() if line.startswith("MAP ")]


def test_the_mini_map_shows_what_lies_around():
    assert [line.split("\t")[0] for line in _map("varrock_square")] == [
        "MAP here",
        "MAP north",
        "MAP west",
        "MAP east",
        "MAP south",
    ]
    assert _map("air_altar") == ["MAP here\tAir Altar\tFalador"], "the region, if not in the name"


def test_without_the_mini_map_the_exits_are_a_sentence():
    assert not _map("varrock_square", "off")
