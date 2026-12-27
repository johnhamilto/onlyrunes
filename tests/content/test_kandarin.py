"""Kandarin: its places, the two guilds' gates, sharks, fire giants and the gnomes."""

from __future__ import annotations

from helpers import champion, do, kitted, output, settle

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS, REGIONS, ROOMS, SHOPS, TRAVEL_HUBS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.quests.journal import cmd_quests
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.fishing import cmd_fish
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def test_the_region_is_on_the_map():
    for rm in (
        "camelot",
        "baxtorian_falls",
        "waterfall_cave",
        "tree_gnome_stronghold",
        "fishing_guild",
        "yanille",
        "magic_guild",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Kandarin", f"{rm} in Kandarin"
    assert ROOMS["seers_village"]["exits"].get("castle") == "camelot", "seers -> camelot"
    assert (
        ROOMS["ardougne"]["exits"].get("falls") == "baxtorian_falls"
        and ROOMS["ardougne"]["exits"].get("gnome") == "tree_gnome_stronghold"
        and ROOMS["ardougne"]["exits"].get("yanille") == "yanille"
    ), "ardougne -> falls/gnome/yanille"
    assert "falls" in ROOMS["ardougne"]["desc"] and "yanille" in ROOMS["ardougne"]["desc"], (
        "ardougne polish keeps the keywords"
    )
    assert (
        TRAVEL_HUBS.get("yanille") == "yanille"
        and TRAVEL_HUBS.get("gnome stronghold") == "tree_gnome_stronghold"
    ), "hubs registered"


def test_the_guilds_ask_for_a_level():
    lo = Player("Low")
    lo.members = True
    lo.location = "seers_village"
    out = output(cmd_go, lo, "guild")
    assert lo.location == "seers_village" and "68" in out, f"fishing guild refuses fishing 1: {out}"
    lo.skills["fishing"] = XP_TABLE[68]
    output(cmd_go, lo, "guild")
    assert lo.location == "fishing_guild", "fishing 68 admitted"
    lo.location = "yanille"
    out = output(cmd_go, lo, "guild")
    assert lo.location == "yanille" and "66" in out, f"magic guild refuses magic 1: {out}"
    lo.skills["magic"] = XP_TABLE[66]
    output(cmd_go, lo, "guild")
    assert lo.location == "magic_guild", "magic 66 admitted"
    assert "blood rune" in SHOPS["magic_guild"], "guild shop stocks blood runes"


def test_sharks_need_the_level():
    ps = champion(room="fishing_guild", food="lobster")
    ps.add("harpoon")
    got = False
    for _ in range(60):
        output(cmd_fish, ps, "")
        if ps.has("raw shark"):
            got = True
            break
    assert got, "level 99 harpoons sharks"
    mid = Player("Mid")
    mid.members = True
    mid.skills["fishing"] = XP_TABLE[70]  # below 76: swordfish, not shark
    mid.location = "fishing_guild"
    mid.add("harpoon")
    for _ in range(60):
        output(cmd_fish, mid, "")
    assert not mid.has("raw shark") and mid.has("raw swordfish"), (
        "fishing 70 gets swordfish, never sharks"
    )


def test_sharks_cook_on_a_range():
    ps = kitted("lumbridge_castle", raw_shark=5)
    for _ in range(12):
        if not ps.has("raw shark"):
            break
        output(cmd_cook, ps, "raw shark")
    cooked = ps.count("shark")
    assert cooked >= 1, f"sharks cook on a range: {cooked}"
    assert ITEMS["shark"]["heal"] == 20, "shark heals 20"


def test_fire_giants():
    assert "fire giant" in MONSTERS and MONSTERS["fire giant"]["level"] == 86, (
        "fire giant registered"
    )
    assert any(d[0] == "rune scimitar" for d in MONSTERS["fire giant"]["drops"]), (
        "rune scimitar on the table"
    )
    p6 = champion()
    p6.location = "waterfall_cave"
    do(p6, "fight fire giant")
    settle(p6)
    assert p6.combat is None and p6.hp > 0, "fire giant killable"


def test_the_gnome_course_takes_beginners():
    g = Player("Gnomeling")
    g.members = True
    g.location = "tree_gnome_stronghold"
    xp0 = g.skills["agility"]
    for _ in range(6):
        do(g, "agility")
        g.hp = g.max_hp
    assert g.skills["agility"] > xp0, "gnome course trains level-1 agility"


def test_the_journal_and_the_save_know_both_quests():
    p7 = champion()
    p7.quests["waterfall_quest"] = "amulet"
    p7.quests["merlins_crystal"] = "shatter"
    p7.add("excalibur")
    blob = player_to_json(p7)
    p72 = player_from_json(blob)
    assert (
        p72.quests.get("waterfall_quest") == "amulet"
        and p72.quests.get("merlins_crystal") == "shatter"
        and p72.has("excalibur")
    ), "stages + excalibur survive"
    j = Player("J")
    out = output(cmd_quests, j, "")
    assert "Waterfall Quest" in out and "Merlin's Crystal" in out, "journal lists both quests"
    assert "start: Almera" in out and "start: King Arthur" in out, "start hints shown"
