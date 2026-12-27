"""Crafting: cutting gems and making jewellery."""

from __future__ import annotations

from helpers import do, kitted, output

from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES, cmd_craft


def test_cutting_gems():
    p = kitted(level=80)
    p.add("uncut sapphire")
    out = do(p, "cut sapphire")
    assert "chisel" in out, f"cut needs chisel: {out}"
    p.add("chisel")
    out = do(p, "cut sapphire")
    assert p.has("sapphire"), f"gem cut: {out}"
    assert "crafting xp" in out, f"crafting xp for cut: {out}"
    p.add("uncut ruby", 3)
    out = do(p, "cut ruby 3")
    assert p.count("ruby") == 3, f"batch gem cutting: {out}"


def test_jewellery():
    p = kitted(level=80, sapphire=1, ruby=3)
    out = output(cmd_craft, p, "sapphire amulet")
    assert "furnace" in out, f"jewellery needs furnace: {out}"
    p.location = "al_kharid_square"  # has furnace
    out = output(cmd_craft, p, "sapphire amulet")
    assert "gold bar" in out, f"jewellery needs gold bar: {out}"
    p.add("gold bar", 5)
    out = output(cmd_craft, p, "sapphire amulet")
    assert p.has("sapphire amulet"), f"sapphire amulet crafted: {out}"
    out = output(cmd_craft, p, "gold ring")
    assert p.has("gold ring"), f"gold ring crafted (no gem): {out}"
    out = do(p, "craft ruby ring 5")  # only 3 rubies/gold bars left
    assert p.count("ruby ring") == 3 and ("need a ruby" in out or "need a gold bar" in out), (
        f"batch jewellery stops when out: rings={p.count('ruby ring')} {out[-200:]}"
    )
    output(p.equip_item, "sapphire amulet", True)
    assert p.equipment["amulet"] == "sapphire amulet", "amulet wearable"
    assert ITEMS["sapphire amulet"]["equip"]["amagic"] == 2, "amulet carries stats"


def test_dragonhide_is_no_money_machine():
    for n, (mat, q, _l, _x) in CRAFT_RECIPES.items():
        if "d'hide" in n:
            value, cost = ITEMS[n]["value"], ITEMS[mat]["value"] * q
            assert value - cost < 0.5 * value, f"{n} is not a money machine"
