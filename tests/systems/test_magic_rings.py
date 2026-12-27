"""Rings made by enchanting: recoil, life, forging and wealth."""

from __future__ import annotations

import random

from helpers import do, kitted, output, player, send_flat

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.systems.combat.attacks import struck
from onlyrunes.systems.combat.fight import combat_action
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.turns import monster_turn
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.skills.jewellery import cmd_enchant


def test_enchanting():
    p = kitted(level=80)
    out = output(cmd_enchant, p, "")
    assert "ring of recoil" in out, f"enchant lists rings: {out}"
    p.add("sapphire ring")
    out = output(cmd_enchant, p, "sapphire ring")
    assert "cosmic" in out and p.has("sapphire ring"), f"enchant needs runes: {out}"
    p.add("cosmic rune", 10)
    p.add("water rune", 10)
    p.add("air rune", 10)
    p.add("fire rune", 10)
    p.add("earth rune", 20)
    out = output(cmd_enchant, p, "sapphire ring")
    assert p.has("ring of recoil"), f"ring of recoil made: {out}"
    assert not p.has("sapphire ring"), "base ring consumed"
    assert "magic xp" in out, f"magic xp granted: {out}"
    p.add("emerald ring")
    p.add("ruby ring")
    p.add("diamond ring")
    output(cmd_enchant, p, "emerald ring")
    output(cmd_enchant, p, "ruby ring")
    output(cmd_enchant, p, "diamond ring")
    assert all(p.has(r) for r in ("ring of life", "ring of forging", "ring of wealth")), (
        "all four enchants"
    )


def test_recoil_hurts_the_attacker_but_does_not_kill():
    p = kitted(level=80)
    p.add("ring of recoil")
    output(p.equip_item, "ring of recoil", True)
    q = new_monster(Player(), "cow")
    q["cur"] = 5
    random.seed(0)
    buf = ""
    for _ in range(60):
        buf += output(monster_turn, p, q)
        if "recoil bites back" in buf:
            break
    assert "recoil bites back" in buf and q["cur"] < 5, f"recoil bites back: {buf[-150:]}"
    q["cur"] = 1
    buf = output(struck, p, q, 5)
    assert q["cur"] == 1, "recoil can't kill"


def test_life_takes_you_home():
    p = kitted("wilderness_edge", 80)
    p.add("ring of life")
    output(p.equip_item, "ring of life", True)
    for f in [i for i in list(p.inventory) if "heal" in ITEMS.get(i, {})]:
        p.take(f, p.count(f))  # no food left: autoeat can't outrank the ring
    p.combat = new_monster(Player(), "skeleton")
    p.hp = max(1, p.max_hp // 10)
    out = output(combat_action, p, "attack")
    assert p.location == "lumbridge_castle" and p.combat is None, (
        f"ring of life saves you: {out[-200:]}"
    )
    assert p.equipment["ring"] is None, "ring consumed"


def test_forging_never_wastes_ore():
    p = kitted("al_kharid_square", 80)
    p.add("ring of forging")
    output(p.equip_item, "ring of forging", True)
    p.add("iron ore", 10)
    out = do(p, "smelt iron 10")
    assert p.count("iron bar") == 10, f"forging never fails: {out}"


def test_wealth_adds_coins():
    p = kitted(level=80)
    m_fake = {"drops": [("coins", 100, 100, 1.0)], "name": "test"}
    p.equipment["ring"] = None
    c0 = p.count("coins")
    output(_roll_drops, p, m_fake)
    plain = p.count("coins") - c0
    p.add("ring of wealth")
    output(p.equip_item, "ring of wealth", True)
    c0 = p.count("coins")
    output(_roll_drops, p, m_fake)
    rich = p.count("coins") - c0
    assert plain == 100 and rich == 125, f"wealth boosts coins 25%: {plain} vs {rich}"


def test_naming_the_amulet_leaves_the_ring_alone(in_browser):
    p = player(ruby_amulet=1, ruby_ring=1, cosmic_rune=2, fire_rune=10)
    send_flat(p, "enchant ruby amulet")
    assert p.has("amulet of strength") and p.has("ruby ring"), (
        f"an amulet, not the ring: {p.inventory}"
    )
