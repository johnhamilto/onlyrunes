"""Recipe for Disaster: the 40-QP gate, the frozen banquet's sequential
courses, Flambeed's bucket-of-water rule, cooking gauntlets, and the
barrows gloves."""

import contextlib
import io
import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.systems.records.goals import next_goal


def do(p, cmd):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        dispatch(p, cmd)
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", b.getvalue())


def flat(s):
    return " ".join(s.split())


def maxed(name):
    p = Player(name)
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.add("dragon scimitar")
    p.equip_item("dragon scimitar", silent=True)
    p.style = "melee"
    p.attack_type = "crush"
    p.hp = p.max_hp
    return p


def kill(p, mon, cap=250):
    do(p, f"fight {mon}")
    n = 0
    while p.combat is not None and n < cap:
        p.hp = p.max_hp
        do(p, "attack")
        n += 1
    return p.combat is None


def burns(wear):
    random.seed(8)
    chef.inventory.clear()
    chef.add("raw swordfish", 200)
    if wear:
        chef.add("cooking gauntlets")
        chef.equip_item("cooking gauntlets", silent=True)
    else:
        chef.equipment["gloves"] = None
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(8):
            dispatch(chef, "cook raw swordfish 25")
    return chef.count("burnt swordfish")


def test_the_40_qp_gate():
    novice = maxed("Novice")
    novice.location = "lumbridge_castle"
    out = do(novice, "talk gypsy")
    assert (
        quest_stage(novice, "recipe_for_disaster") == "not_started"
        and "forty quest points" in flat(out).lower()
    ), ("gate refuses under 40 QP", flat(out)[:180])
    out = do(novice, "go banquet")
    assert novice.location == "lumbridge_castle" and "Recipe for Disaster" in flat(out), (
        "the banquet is sealed",
        flat(out)[:160],
    )


def test_a_seasoned_hero_starts_it():
    global chef
    p = maxed("Hero")
    for k in ALL_QUESTS:
        if k != "recipe_for_disaster":
            p.quests[k] = "complete"
    assert quest_points(p) >= 40, ("hero holds 40+ QP", quest_points(p))
    p.location = "lumbridge_castle"
    out = do(p, "talk gypsy")
    assert quest_stage(p, "recipe_for_disaster") == "agrith", (
        "Gypsy Aris starts the quest",
        out[:200],
    )
    # --- courses arrive one at a time ---
    mons = room_monsters(p, "banquet_hall")
    assert (
        mons.count("agrith-na-na") == 1 and "flambeed" not in mons and "culinaromancer" not in mons
    ), ("only the first course is served", str(mons))
    do(p, "go banquet")
    assert p.location == "banquet_hall", "the frozen banquet admits the quester"
    won = kill(p, "agrith-na-na")
    assert won and quest_stage(p, "recipe_for_disaster") == "flambeed", (
        "Agrith-Na-Na falls, Flambeed is served"
    )
    assert "flambeed" in room_monsters(p, "banquet_hall") and "agrith-na-na" not in room_monsters(
        p, "banquet_hall"
    ), "the next course replaces the last"
    # --- Flambeed's heat: measured with and without water ---
    dry = maxed("Dry")
    m = new_monster(Player(), "flambeed")
    m["cur"] = 10**9
    for _ in range(300):
        with contextlib.redirect_stdout(io.StringIO()):
            resolve_player_hit(dry, m)
    dmg_dry = 10**9 - m["cur"]
    wet = maxed("Wet")
    wet.add("bucket of water")
    m2 = new_monster(Player(), "flambeed")
    m2["cur"] = 10**9
    for _ in range(300):
        with contextlib.redirect_stdout(io.StringIO()):
            resolve_player_hit(wet, m2)
    dmg_wet = 10**9 - m2["cur"]
    assert dmg_wet > dmg_dry * 1.5, (
        "a bucket of water keeps your blade cool",
        f"wet {dmg_wet} vs dry {dmg_dry}",
    )
    # the questing hero carries water and finishes the course
    p.add("bucket of water")
    won = kill(p, "flambeed")
    assert (
        won and quest_stage(p, "recipe_for_disaster") == "karamel" and p.has("cooking gauntlets")
    ), "Flambeed gutters out, gauntlets found"
    # --- cooking gauntlets steady the pan ---
    chef = Player("Chef")
    chef.members = True
    chef.skills["cooking"] = XP_TABLE[52]  # swordfish needs 50; still burny
    chef.location = "lumbridge_castle"
    bare_burns = burns(False)
    glove_burns = burns(True)
    assert glove_burns < bare_burns, (
        "cooking gauntlets burn less food",
        f"gloves {glove_burns} vs bare {bare_burns}",
    )
    # --- Karamel, then the chef himself ---
    p.location = "banquet_hall"
    won = kill(p, "karamel")
    assert won and quest_stage(p, "recipe_for_disaster") == "culinaromancer", (
        "Karamel shatters, the chef steps through"
    )
    ck0 = p.skills["cooking"]
    won = kill(p, "culinaromancer")
    assert won and quest_stage(p, "recipe_for_disaster") == "complete", (
        "the Culinaromancer falls, quest complete"
    )
    assert p.has("barrows gloves") and p.skills["cooking"] - ck0 >= 25000, (
        "barrows gloves + xp granted"
    )
    assert room_monsters(p, "banquet_hall") == [], "the hall stands empty at last"
    check_achievements(p)
    assert "gloved" in p.achievements, "Gloved achievement"
    # --- barrows gloves are the new best-in-slot ---
    do(p, "equip barrows gloves")
    assert p.equipment.get("gloves") == "barrows gloves", "barrows gloves equip"
    best = max(
        (
            (i, d["equip"].get("str", 0))
            for i, d in ITEMS.items()
            if d.get("equip", {}).get("slot") == "gloves"
        ),
        key=lambda t: t[1],
    )
    assert best[0] == "barrows gloves", ("barrows gloves are the strongest gloves", str(best))


def test_the_goal_ladder_points_at_dessert():
    q = maxed("Ladder")
    for k in ALL_QUESTS:
        q.quests[k] = "complete"
    q.quests["recipe_for_disaster"] = "not_started"
    q.barrows_loots = 3
    q.add("rune defender")
    q.kills = 500
    q.bosses = [
        "obor",
        "tztok-jad",
        "general graardor",
        "kree'arra",
        "k'ril tsutsaroth",
        "commander zilyana",
        "kalphite queen",
        "dagannoth rex",
        "dagannoth prime",
        "dagannoth supreme",
        "the nightmare",
        "callisto",
        "venenatis",
        "vet'ion",
        "corporeal beast",
        "kraken",
        "cerberus",
        "abyssal sire",
        "grotesque guardians",
        "thermonuclear smoke devil",
        "vorkath",
        "crystalline hunllef",
    ]
    g = next_goal(q)
    assert "RECIPE FOR DISASTER" in g, ("goal points at Recipe for Disaster", g)
    q.quests["recipe_for_disaster"] = "complete"
    g = next_goal(q)
    assert "INFERNO" in g, ("then the Inferno", g)
