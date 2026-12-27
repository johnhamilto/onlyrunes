"""Skilling expansion: gems/jewellery, RC altars, yew/magic + fletching, capes."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.fletching import cmd_fletch
from onlyrunes.systems.skills.gathering import cmd_chop, cmd_mine
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.skills.runecraft import cmd_craftrune
from onlyrunes.systems.skills.skillcapes import cmd_skillcape
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_skilling():
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    p.members = True
    # --- mining strikes gems ---
    p.location = "al_kharid_mine"
    found = False
    for _ in range(300):
        run(cmd_mine, p, "iron")
        if any(p.has(g) for g in GEM_CUT):
            found = True
            break
    assert found, "mining strikes gems"
    # --- cutting ---
    p.add("uncut sapphire")
    out = run(dispatch, p, "cut sapphire")
    assert "chisel" in out, ("cut needs chisel", out)
    p.add("chisel")
    out = run(dispatch, p, "cut sapphire")
    assert p.has("sapphire"), ("gem cut", out)
    assert "crafting xp" in out, ("crafting xp for cut", out)
    p.add("uncut ruby", 3)
    out = run(dispatch, p, "cut ruby 3")
    assert p.count("ruby") == 3, ("batch gem cutting", out)
    # --- jewellery ---
    out = run(cmd_craft, p, "sapphire amulet")
    assert "furnace" in out, ("jewellery needs furnace", out)
    p.location = "al_kharid_square"      # has furnace
    out = run(cmd_craft, p, "sapphire amulet")
    assert "gold bar" in out, ("jewellery needs gold bar", out)
    p.add("gold bar", 5)
    out = run(cmd_craft, p, "sapphire amulet")
    assert p.has("sapphire amulet"), ("sapphire amulet crafted", out)
    out = run(cmd_craft, p, "gold ring")
    assert p.has("gold ring"), ("gold ring crafted (no gem)", out)
    out = run(dispatch, p, "craft ruby ring 5")   # only 3 rubies/gold bars left
    assert (p.count("ruby ring") == 3
          and ("need a ruby" in out or "need a gold bar" in out)), ("batch jewellery stops when out", f"rings={p.count('ruby ring')} {out[-200:]}")
    run(p.equip_item, "sapphire amulet", True)
    assert p.equipment["amulet"] == "sapphire amulet", "amulet wearable"
    assert ITEMS["sapphire amulet"]["equip"]["amagic"] == 2, "amulet carries stats"
    # --- runecrafting altars ---
    p.location = "al_kharid_square"
    out = run(cmd_go, p, "altar")
    assert p.location == "fire_altar", ("fire altar reachable", out)
    p.add("rune essence", 10)
    out = run(dispatch, p, "craftrune all")
    assert not p.has("rune essence"), ("all the essence went", out)
    assert p.count("fire rune") >= 10, ("fire runes crafted", out)
    assert p.count("fire rune") >= 20, ("mastery multiplier fired", out)
    for room, rune in [("mind_altar", "mind rune"), ("water_altar", "water rune"),
                       ("earth_altar", "earth rune"), ("body_altar", "body rune")]:
        p.location = room
        p.add("rune essence", 2)
        out = run(cmd_craftrune, p, "")
        assert p.has(rune), (f"{rune} craftable", out)
    # altars are connected both ways
    for hub, ex, altar in [("monastery", "altar", "mind_altar"),
                           ("swamp", "altar", "water_altar"),
                           ("varrock_east_bank", "altar", "earth_altar"),
                           ("barbarian_village", "altar", "body_altar")]:
        ok = ROOMS[hub]["exits"].get(ex) == altar and \
             ROOMS[altar]["exits"].get("out") == hub
        assert ok, f"{altar} wired"
    # --- yew & magic trees + fletching ---
    p.location = "lumbridge_church"
    p.add("bronze axe")
    got = False
    for _ in range(40):
        run(cmd_chop, p, "yew")
        if p.has("yew logs"):
            got = True
            break
    assert got, "yew chopped at the church"
    p.location = "catherby"
    got = False
    for _ in range(60):
        run(cmd_chop, p, "magic")
        if p.has("magic logs"):
            got = True
            break
    assert got, "magic tree chopped at catherby"
    p.add("knife")
    p.add("magic logs", 1)
    out = run(cmd_fletch, p, "magic shortbow (u)")
    assert p.has("magic shortbow (u)"), ("magic shortbow fletched (u)", out)
    p.add("bow string")
    out = run(cmd_fletch, p, "magic shortbow")
    assert p.has("magic shortbow"), ("magic shortbow strung", out)
    assert "magic shortbow" in SPECIAL_ATTACKS, "fletched bow has the spec"
    # --- skill capes ---
    p.location = "draynor_village"
    out = run(cmd_skillcape, p, "cooking")
    assert "level 99" in out, ("cape refused below 99", out)
    p.skills["cooking"] = XP_TABLE[99]
    out = run(cmd_skillcape, p, "cooking")
    assert "99,000" in out, ("cape needs coins", out)
    p.add("coins", 200000)
    out = run(cmd_skillcape, p, "cooking")
    assert p.has("cooking cape"), ("cooking cape bought", out)
    run(p.equip_item, "cooking cape", True)
    assert p.equipment["cape"] == "cooking cape", "cape wearable at 99"
    assert p.equip_bonus("dslash") >= 9, "cape has +9 defences"
    q = Player("Noob")
    q.add("cooking cape")
    out = run(q.equip_item, "cooking cape")
    assert q.equipment["cape"] is None, ("cape blocked below 99", out)
    out = run(cmd_talk, p, "wise")
    assert "cooking cape" in out, ("wise old man lists mastery", out)
    p.location = "lumbridge_castle"
    out = run(cmd_skillcape, p, "cooking")
    assert "Draynor" in out, ("skillcape needs draynor", out)
