"""Kandarin completion: Camelot + Merlin's Crystal, Baxtorian Falls +
Waterfall Quest, fire giants, gnome course, Fishing/Magic Guild gates,
sharks, and excalibur's ward."""

import contextlib
import io

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS, REGIONS, ROOMS, SHOPS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.firemaking import cmd_light
from onlyrunes.systems.skills.fishing import cmd_fish
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def fresh_max():
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    run(dispatch, p, "style slash")
    p.add("swordfish", 500)
    return p


def test_kandarin():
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
    lo = Player("Low")
    lo.members = True
    lo.location = "seers_village"
    out = run(cmd_go, lo, "guild")
    assert lo.location == "seers_village" and "68" in out, ("fishing guild refuses fishing 1", out)
    lo.skills["fishing"] = XP_TABLE[68]
    run(cmd_go, lo, "guild")
    assert lo.location == "fishing_guild", "fishing 68 admitted"
    lo.location = "yanille"
    out = run(cmd_go, lo, "guild")
    assert lo.location == "yanille" and "66" in out, ("magic guild refuses magic 1", out)
    lo.skills["magic"] = XP_TABLE[66]
    run(cmd_go, lo, "guild")
    assert lo.location == "magic_guild", "magic 66 admitted"
    assert "blood rune" in SHOPS["magic_guild"], "guild shop stocks blood runes"
    ps = fresh_max()
    ps.location = "fishing_guild"
    ps.add("harpoon")
    got = False
    for _ in range(60):
        run(cmd_fish, ps, "")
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
        run(cmd_fish, mid, "")
    assert not mid.has("raw shark") and mid.has("raw swordfish"), (
        "fishing 70 gets swordfish, never sharks"
    )
    ps.location = "catherby"
    ps.add("raw shark", 5)
    run(cmd_light, ps, "") if hasattr(a, "cmd_light") else None
    cooked = 0
    ps.location = "lumbridge_castle"  # castle range
    for _ in range(12):
        if not ps.has("raw shark"):
            break
        run(cmd_cook, ps, "raw shark")
        cooked = ps.count("shark")
    assert cooked >= 1, ("sharks cook on a range", str(cooked))
    assert ITEMS["shark"]["heal"] == 20, "shark heals 20"
    p4 = fresh_max()
    p4.location = "baxtorian_falls"
    out = run(cmd_go, p4, "cave")
    assert p4.location == "baxtorian_falls" and "Waterfall" in out, ("cave sealed pre-amulet", out)
    out = do(p4, "talk")
    assert quest_stage(p4, "waterfall_quest") == "started", ("almera starts the quest", out)
    out = run(cmd_search, p4, "")
    assert p4.has("glarial's amulet") and quest_stage(p4, "waterfall_quest") == "amulet", (
        "tombstone yields the amulet",
        out,
    )
    atk0, str0 = p4.skills["attack"], p4.skills["strength"]
    qp0 = quest_points(p4)
    run(cmd_go, p4, "cave")
    settle(p4)
    assert p4.location == "waterfall_cave", "cave opens with the amulet"
    out = run(cmd_search, p4, "")
    assert quest_stage(p4, "waterfall_quest") == "complete", ("chalice completes the quest", out)
    assert quest_points(p4) == qp0 + 1, "+1 QP"
    assert p4.skills["attack"] - atk0 >= 27500 and p4.skills["strength"] - str0 >= 27500, (
        "13,750 attack AND strength xp",
        f"atk +{p4.skills['attack'] - atk0}",
    )
    p5 = fresh_max()
    p5.quests.pop("merlins_crystal", None)
    p5.location = "camelot"
    out = do(p5, "talk")
    assert quest_stage(p5, "merlins_crystal") == "excalibur", ("arthur sends you to the lady", out)
    out = run(cmd_search, p5, "")
    assert "EXCALIBUR" in out and quest_stage(p5, "merlins_crystal") == "excalibur", (
        "crystal shrugs off bare hands",
        out,
    )
    p5.location = "catherby"
    for it in list(p5.inventory):
        if it == "bread":
            p5.take("bread", p5.count("bread"))
    out = do(p5, "talk")
    assert not p5.has("excalibur"), ("lady tests with bread (refused empty-handed)", out)
    p5.add("bread")
    out = do(p5, "talk")
    assert (
        p5.has("excalibur")
        and not p5.has("bread")
        and quest_stage(p5, "merlins_crystal") == "shatter"
    ), ("bread buys the blade", out)
    qp0 = quest_points(p5)
    p5.location = "camelot"
    out = run(cmd_search, p5, "")
    assert quest_stage(p5, "merlins_crystal") == "complete", ("excalibur shatters the crystal", out)
    assert quest_points(p5) == qp0 + 6, "+6 QP"
    run(p5.equip_item, "excalibur", True)
    assert p5.equipment.get("weapon") == "excalibur", "excalibur wearable post-quest"
    # the ward: spec grants +8 defence for the fight
    p5.location = "lumbridge_forest"
    run(dispatch, p5, "fight goblin")
    if p5.combat is not None:
        p5.spec_energy = 100
        out = do(p5, "spec")
        assert p5.stat_boost.get("defence", 0) >= 8 or p5.combat is None, (
            "Sanctuary hardens the guard",
            out,
        )
        settle(p5)
    assert p5.stat_boost.get("defence", 0) == 0, "excalibur ward clears after combat"
    assert "fire giant" in MONSTERS and MONSTERS["fire giant"]["level"] == 86, (
        "fire giant registered"
    )
    assert any(d[0] == "rune scimitar" for d in MONSTERS["fire giant"]["drops"]), (
        "rune scimitar on the table"
    )
    p6 = fresh_max()
    p6.location = "waterfall_cave"
    run(dispatch, p6, "fight fire giant")
    settle(p6)
    assert p6.combat is None and p6.hp > 0, "fire giant killable"
    g = Player("Gnomeling")
    g.members = True
    g.location = "tree_gnome_stronghold"
    xp0 = g.skills["agility"]
    for _ in range(6):
        run(dispatch, g, "agility")
        g.hp = g.max_hp
    assert g.skills["agility"] > xp0, "gnome course trains level-1 agility"
    p7 = fresh_max()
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
    out = run(cmd_quests, j, "")
    assert "Waterfall Quest" in out and "Merlin's Crystal" in out, "journal lists both quests"
    assert "start: Almera" in out and "start: King Arthur" in out, "start hints shown"
