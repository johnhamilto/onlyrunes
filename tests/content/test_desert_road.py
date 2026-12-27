"""The Kharidian Desert: heat, waterskins, Pollnivneach and Nardah."""

from __future__ import annotations

import random

from helpers import champion, do, output, settle

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.skills.thieving import cmd_pickpocket
from onlyrunes.systems.world.walking import cmd_go


def test_the_sun_burns_without_water():
    p = champion(room="shantay_pass")
    buf = ""
    for _ in range(20):
        buf += do(p, "look")
    assert "sears you" in buf and p.hp < p.max_hp, f"sun burns without waterskins: {buf[-200:]}"
    p.hp = p.max_hp
    p.add("waterskin", 5)
    buf = ""
    for _ in range(20):
        buf += do(p, "look")
    assert "waterskin" in buf and p.hp == p.max_hp, f"waterskins keep you whole: {buf[-200:]}"
    assert p.count("waterskin") < 5, "skins consumed"


def test_no_heat_outside_the_desert():
    p = Player("Towny")
    p.location = "lumbridge_castle"
    p.hp = 5
    for _ in range(20):
        do(p, "look")
    assert p.hp > 5, "no heat outside the desert"


def test_the_road_south_to_nardah():
    p = champion(room="al_kharid_square")
    p.add("waterskin", 60)
    assert ROOMS["al_kharid_square"]["exits"].get("south") == "shantay_pass", "pass off al kharid"
    output(cmd_go, p, "south")
    output(cmd_go, p, "south")
    settle(p)
    assert p.location == "desert_road" and ROOMS["desert_road"].get("hostile"), (
        "dunes reachable + hostile"
    )
    output(cmd_go, p, "south")
    assert p.location == "pollnivneach", "pollnivneach"
    p.inventory.pop("coins")
    random.seed(3)
    got = False
    for _ in range(30):
        output(cmd_pickpocket, p, "menaphite thug")
        if p.count("coins") > 0:
            got = True
            break
    assert got, "thug pickpocketing works"
    output(cmd_go, p, "south")
    assert p.location == "nardah", "nardah"
    p.hp = 10
    p.poison = 3
    p.prayer_points = 0
    out = output(cmd_pray, p, "altar")
    assert p.hp == p.max_hp and p.poison == 0 and p.prayer_points == p.prayer_max(), (
        f"nardah fountain full blessing: {out}"
    )
