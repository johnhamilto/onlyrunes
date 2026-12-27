"""Bonfires: five logs for extra hitpoints that last a number of kills."""

from __future__ import annotations

from helpers import player, quietly, send_flat

from onlyrunes.core.player import Player
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.victory import victory
from onlyrunes.web.api import player_from_json, player_to_json


def test_a_bonfire_warms_you_for_its_kills(in_browser):
    p = player(tinderbox=1, magic_logs=6, oak_logs=4)
    assert send_flat(p, "bonfire oak")[1]["failed"] and p.count("oak logs") == 4, "four are too few"
    send_flat(p, "bonfire magic")
    assert p.max_hp == 104 and p.hp == 104 and p.count("magic logs") == 1, (
        f"warm: {(p.max_hp, p.hp)}"
    )
    p.add("magic logs", 9)
    send_flat(p, "bonfire magic")
    assert p.max_hp == 104, "it does not stack"
    p = player_from_json(player_to_json(p))
    assert p.max_hp == 104 and p.bonfire["left"] == 60, "saved"
    p.bonfire["left"] = 1
    quietly(victory, p, new_monster(Player(), "cow"))
    assert p.max_hp == 99 and p.hp <= 99 and p.bonfire is None, f"it ends after its kills: {p.hp}"
    assert send_flat(player(level=59, tinderbox=1, yew_logs=5), "bonfire yew")[1]["failed"], "level"
