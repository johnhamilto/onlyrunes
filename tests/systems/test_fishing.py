"""Fishing: by the fish's name, by the tool, by your level; and faster harpoons."""

from __future__ import annotations

import random

import pytest
from helpers import kitted, output, player, rolls, send_flat

from onlyrunes.systems.skills.fishing import cmd_fish

pytestmark = pytest.mark.usefixtures("in_browser")


def test_naming_the_fish_or_the_tool():
    p = player("fishing_guild", harpoon=1, small_fishing_net=1)
    for want in ("tuna", "swordfish", "shark", "monkfish"):
        with rolls(0.0):
            send_flat(p, "fish " + want)
        assert p.count("raw " + want) == 1, f"{'fish ' + want}: {p.inventory}"
    with rolls(0.0):
        send_flat(p, "fish harpoon")
    assert p.count("raw shark") == 2, f"a tool gives its best fish: {p.inventory}"
    assert send_flat(player("fishing_guild", harpoon=1), "fish monkfish")[1]["failed"], (
        "no net, no monkfish"
    )
    assert "82" in send_flat(player("mos_le_harmless", 81, fishing_rod=1), "fish")[0], "level"


@pytest.mark.parametrize(
    ("room", "tool", "fish"),
    [
        ("tai_bwo_wannai", "karambwan vessel", "karambwan"),
        ("mos_le_harmless", "fishing rod", "anglerfish"),
        ("wilderness_wastes", "lobster pot", "dark crab"),
    ],
)
def test_the_best_fish_have_their_own_places(room, tool, fish):
    p = player(room)
    p.inventory[tool] = 1
    with rolls(0.0):
        send_flat(p, "fish")
    assert p.has("raw " + fish), f"{fish}: {p.inventory}"


def test_anglerfish_heal_beyond_your_maximum():
    p = player(anglerfish=1)
    p.hp = 95
    send_flat(p, "eat anglerfish")
    assert p.hp == 117, f"anglerfish goes over: {p.hp}"


@pytest.mark.parametrize(
    ("lvl", "items", "line", "want"),
    [
        (60, {"dragon_harpoon": 1}, "tuna", 400),
        (61, {"dragon_harpoon": 1}, "tuna", 333),
        (99, {"harpoon": 1, "dragon_harpoon": 1, "crystal_harpoon": 1}, "shark", 296),
        (99, {"crystal_harpoon": 1, "lobster_pot": 1}, "lobster", 400),
    ],
)
def test_harpoon_speed(lvl, items, line, want):
    p = player("fishing_guild", lvl, **items)
    assert send_flat(p, f"fish {line} all")[1]["beat"] == want, (
        f"harpoon {lvl} {line}: {send_flat(p, 'stop')}"
    )


def test_singing_a_crystal_harpoon():
    p = player(dragon_harpoon=1, crystal_shard=39)
    assert send_flat(p, "craft crystal harpoon")[1]["failed"] and p.has("dragon harpoon"), (
        "one shard short"
    )
    p.add("crystal shard")
    send_flat(p, "craft crystal harpoon")
    assert p.inventory == {"crystal harpoon": 1}, f"sung: {p.inventory}"


def _fisher(room):
    return kitted(room, 90, lobster_pot=1, harpoon=1, small_fishing_net=1)


def test_lobsters_at_musa_point():
    p = _fisher("karamja_port")
    random.seed(3)
    got = False
    for _ in range(40):
        output(cmd_fish, p, "lobster")
        if p.has("raw lobster"):
            got = True
            break
    assert got, "musa point lobsters by name"
    out = output(cmd_fish, p, "boot")
    assert "Spots:" in out, f"unknown fish lists spots: {out}"


def test_the_net_at_draynor():
    p = _fisher("draynor_village")
    random.seed(3)
    got = False
    for _ in range(30):
        output(cmd_fish, p, "")
        if p.has("raw shrimp") or p.has("raw anchovies"):
            got = True
            break
    assert got, "draynor net fishing"
