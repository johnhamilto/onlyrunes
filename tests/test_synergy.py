"""Skilling synergies: campfires, ring enchanting, thieving stalls."""

import contextlib
import io
import json

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.food import cmd_eat
from onlyrunes.systems.combat.fight import combat_action
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import player_recoil, resolve_monster_hit
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.skills.cooking import _has_fire, cmd_cook
from onlyrunes.systems.skills.jewellery import GEM_CUT, cmd_enchant
from onlyrunes.systems.skills.thieving import cmd_steal
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_synergy():
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    p.members = True
    # --- campfires enable cooking ---
    p.location = "lumbridge_forest"  # no range here
    p.add("raw trout", 2)
    out = run(cmd_cook, p, "raw trout")
    assert "fire" in out and p.has("raw trout"), ("cooking blocked without fire", out)
    p.add("tinderbox")
    p.add("logs", 2)
    out = run(dispatch, p, "light logs")
    assert _has_fire(p), ("fire lit", out)
    out = run(cmd_cook, p, "raw trout")
    assert p.count("raw trout") <= 1, ("cooked on campfire", out)  # burns count too
    p.fire["left"] = 1
    run(dispatch, p, "look")  # tick burns it out
    assert not _has_fire(p), "fire burns out"
    out = run(cmd_cook, p, "raw trout")
    assert p.has("raw trout"), ("no cooking after burnout", out)
    # --- enchanting ---
    out = run(cmd_enchant, p, "")
    assert "ring of recoil" in out, ("enchant lists rings", out)
    p.add("sapphire ring")
    out = run(cmd_enchant, p, "sapphire ring")
    assert "cosmic" in out and p.has("sapphire ring"), ("enchant needs runes", out)
    p.add("cosmic rune", 10)
    p.add("water rune", 10)
    p.add("air rune", 10)
    p.add("cosmic rune", 10)
    p.add("water rune", 10)
    p.add("air rune", 10)
    p.add("cosmic rune", 10)
    p.add("water rune", 10)
    p.add("air rune", 10)
    p.add("fire rune", 10)
    p.add("earth rune", 20)
    p.add("fire rune", 10)
    p.add("earth rune", 20)
    out = run(cmd_enchant, p, "sapphire ring")
    assert p.has("ring of recoil"), ("ring of recoil made", out)
    assert not p.has("sapphire ring"), "base ring consumed"
    assert "magic xp" in out, ("magic xp granted", out)
    p.add("emerald ring")
    p.add("ruby ring")
    p.add("diamond ring")
    p.add("emerald ring")
    p.add("ruby ring")
    p.add("diamond ring")
    p.add("emerald ring")
    p.add("ruby ring")
    p.add("diamond ring")
    run(cmd_enchant, p, "emerald ring")
    run(cmd_enchant, p, "ruby ring")
    run(cmd_enchant, p, "diamond ring")
    assert all(p.has(r) for r in ("ring of life", "ring of forging", "ring of wealth")), (
        "all four enchants"
    )
    # --- ring of recoil ---
    run(p.equip_item, "ring of recoil", True)
    q = new_monster(Player(), "cow")
    q["cur"] = 5
    buf = ""
    for _ in range(60):
        buf += run(resolve_monster_hit, p, q)
        if "recoil bites back" in buf:
            break
    assert "recoil bites back" in buf and q["cur"] < 5, ("recoil bites back", buf[-150:])
    q["cur"] = 1
    buf = run(player_recoil, p, q, 5)
    assert q["cur"] == 1, "recoil can't kill"
    # --- ring of life ---
    run(p.equip_item, "ring of life", True)
    for f in [i for i in list(p.inventory) if "heal" in ITEMS.get(i, {})]:
        p.take(f, p.count(f))  # no food left: autoeat can't outrank the ring
    p.location = "wilderness_edge"
    p.combat = new_monster(Player(), "skeleton")
    p.hp = max(1, p.max_hp // 10)
    out = run(combat_action, p, "attack")
    assert p.location == "lumbridge_castle" and p.combat is None, (
        "ring of life saves you",
        out[-200:],
    )
    assert p.equipment["ring"] is None, "ring consumed"
    # --- ring of forging ---
    p.add("ring of forging")
    run(p.equip_item, "ring of forging", True)
    p.location = "al_kharid_square"
    p.add("iron ore", 10)
    out = run(dispatch, p, "smelt iron 10")
    assert p.count("iron bar") == 10, ("forging never fails", out)
    # --- ring of wealth ---
    m_fake = {"drops": [("coins", 100, 100, 1.0)], "name": "test"}
    p.equipment["ring"] = None
    c0 = p.count("coins")
    run(_roll_drops, p, m_fake)
    plain = p.count("coins") - c0
    p.add("ring of wealth")
    run(p.equip_item, "ring of wealth", True)
    c0 = p.count("coins")
    run(_roll_drops, p, m_fake)
    rich = p.count("coins") - c0
    assert plain == 100 and rich == 125, ("wealth boosts coins 25%", f"{plain} vs {rich}")
    # --- thieving stalls ---
    p.location = "varrock_square"
    for _ in range(15):  # guards get lucky sometimes
        run(dispatch, p, "steal")
        if p.has("cup of tea"):
            break
    assert p.has("cup of tea"), "tea stall stealable"
    p.location = "ardougne"
    got = False
    for _ in range(30):
        run(cmd_steal, p, "gem")
        if any(p.count(g) > 0 for g in GEM_CUT):
            got = True
            break
    assert got, "gem stall yields uncut gems"
    out = run(dispatch, p, "steal silk 10")
    assert "actions)" in out, ("batch stealing works", out)
    q2 = Player("Low")
    q2.members = True
    q2.location = "ardougne"
    out = run(cmd_steal, q2, "gem")
    assert "level 75" in out, ("stall level gate", out)
    q2.hp = 2
    for _ in range(30):
        run(cmd_steal, q2, "baker")  # too low level? baker needs 20 — gate
    q2.skills["thieving"] = XP_TABLE[21]
    for _ in range(40):
        run(cmd_steal, q2, "baker")
    assert q2.hp >= 1, ("guards never kill you", str(q2.hp))
    # --- look + web wiring ---
    out = run(cmd_look, p, "")
    assert "steal" in out and "gem stall" in out, ("look lists stalls", out)
    chips = json.loads(web_room_actions(p))
    labels = [c["actions"][0]["label"] for c in chips if c["kind"] == "gather"]
    assert labels.count("Steal") == 3, ("web Steal chips", str(labels))
    # cup of tea is food
    p.add("cup of tea")
    p.hp = p.max_hp - 5
    out = run(cmd_eat, p, "cup of tea")
    assert p.hp == p.max_hp - 2, ("tea heals", out)
