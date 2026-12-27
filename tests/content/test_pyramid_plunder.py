"""Pyramid Plunder in Sophanem: eight rooms, richer the deeper you go."""

from __future__ import annotations

from helpers import champion, do, output, rolls

from onlyrunes.content.desert.pyramid_plunder import cmd_plunder
from onlyrunes.core.player import Player
from onlyrunes.core.tables import REGIONS, ROOMS
from onlyrunes.systems.world.walking import cmd_go


def test_the_desert_road_leads_to_the_pyramid():
    for rm in ("sophanem", "plunder_pyramid", "jaldraocht"):
        assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    assert ROOMS["nardah"]["exits"].get("south") == "sophanem", "nardah road south"
    assert ROOMS["sophanem"].get("desert") is True, "sophanem is desert (heat applies)"


def test_a_beginner_is_refused():
    p = Player("Butterfingers")
    p.members = True
    p.location = "plunder_pyramid"
    out = output(cmd_plunder, p, "")
    assert "21" in out, f"thieving 1 refused: {out}"


def test_eight_rooms_and_the_sceptre():
    p = champion()
    p.location = "plunder_pyramid"
    xp0 = p.skills["thieving"]
    c0 = p.count("coins")
    tiers = []
    for _ in range(8):
        out = output(cmd_plunder, p, "")
        for t in range(1, 9):
            if f"Room {t} of 8" in out:
                tiers.append(t)
    assert tiers == list(range(1, 9)), f"eight rooms, deeper each time: {tiers}"
    assert p.count("coins") > c0, "plunder pays"
    assert p.skills["thieving"] > xp0, "thieving xp flows"
    out = do(p, "plunder 5")
    assert "thieving xp" in out and "actions" in out, f"plunder batches: {out[-200:]}"
    # the sceptre, eventually (force the odds)

    with rolls(0.01):
        p.plunder_tier = 7
        output(cmd_plunder, p, "")

    assert p.has("pharaoh's sceptre"), "the sceptre waits in room 8"
    # leaving resets the depth
    output(cmd_go, p, "out")
    output(cmd_go, p, "pyramid")
    out = output(cmd_plunder, p, "")
    assert "Room 1 of 8" in out, f"leaving resets to room 1: {out}"
