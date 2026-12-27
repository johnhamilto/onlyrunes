"""Soul runes and the ancient barrages they cast."""

from __future__ import annotations

from helpers import player, quietly, send_flat

from onlyrunes.core.player import Player
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack


def test_soul_runes(in_browser):
    p = player("soul_altar", 90, rune_essence=1)
    send_flat(p, "craftrune")
    assert p.has("soul rune"), "soul rune"


def test_ice_barrage(in_browser):
    p = player(water_rune=6, blood_rune=2, death_rune=4)
    p.spellbook = "ancient"
    send_flat(p, "autocast ice barrage")
    p.style = "magic"
    m = new_monster(Player(), "cow")
    m["defence"] = 1
    atk = quietly(player_attack, p, m)
    assert p.autocast == "ice barrage" and atk[3] == 30 and not p.inventory, (
        f"ice barrage: {(p.autocast, atk)}"
    )
    assert quietly(player_attack, p, m) is None, "no runes, no cast"
