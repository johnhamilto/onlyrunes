"""Tirannwn: the Underground Pass route, Song of the Elves, the sealed
city, the Gauntlet's Hunllef, Zalcano's pickaxe rule, crystal crafting."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_stage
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


def test_the_route_ardougne_underground_pass_isafdar():
    p = maxed("Elfriend")
    p.location = "ardougne"
    out = do(p, "go pass")
    assert p.location == "underground_pass", ("the pass opens west of Ardougne", out[:120])
    p.combat = None
    p.location = "underground_pass"
    do(p, "go west")
    if p.combat:  # hostile corridor may ambush
        kill(p, p.combat["name"])
        p.location = "isafdar"
    assert p.location == "isafdar", "the pass leads to Isafdar"
    # --- the city is sealed before the quest ---
    p.combat = None
    p.location = "prifddinas_gates"
    out = do(p, "go city")
    assert p.location == "prifddinas_gates" and "Song of the Elves" in flat(out), (
        "Prifddinas sealed pre-quest",
        flat(out)[:160],
    )
    tr = Player("Tourist")
    tr.members = True
    out = do(tr, "travel prifddinas")
    assert tr.location != "prifddinas", ("travel refuses the sealed city too", flat(out)[:160])
    # --- Song of the Elves ---
    assert "fragment of seren" not in room_monsters(p, "prifddinas_gates"), (
        "fragment hidden before the quest"
    )
    p.location = "isafdar"
    p.combat = None
    out = do(p, "talk")
    assert quest_stage(p, "song_of_the_elves") == "seren", ("Eluned starts the quest", out[:200])
    assert "fragment of seren" in room_monsters(p, "prifddinas_gates"), (
        "the Fragment now stands vigil"
    )
    p.location = "prifddinas_gates"
    ag0 = p.skills["agility"]
    won = kill(p, "fragment of seren")
    assert won and quest_stage(p, "song_of_the_elves") == "complete", "Fragment of Seren slain"
    assert p.skills["agility"] - ag0 >= 20000 and p.count("crystal shard") >= 20, (
        "quest xp + shards granted"
    )
    assert "fragment of seren" not in room_monsters(p, "prifddinas_gates"), (
        "fragment despawns after the fall"
    )
    check_achievements(p)
    assert "crystal_singer" in p.achievements, "Crystal Singer achievement"
    # --- the city opens ---
    out = do(p, "go city")
    assert p.location == "prifddinas", ("Prifddinas opens after the quest", out[:120])
    assert ROOMS["prifddinas"].get("bank") and ROOMS["prifddinas"].get("ge"), (
        "the city banks and trades"
    )
    # --- the Gauntlet ---
    do(p, "go gauntlet")
    assert p.location == "the_gauntlet", "gauntlet reachable"
    saw_swap, saw_nado = False, False
    do(p, "fight crystalline hunllef")
    n = 0
    while p.combat is not None and n < 250:
        p.hp = p.max_hp
        out = do(p, "attack")
        if "incoming" in out:
            saw_swap = True
        if "tornadoes" in out:
            saw_nado = True
        n += 1
    assert "crystalline hunllef" in p.bosses, "Hunllef slain"
    assert saw_swap, "style-swap mechanic fired"
    assert saw_nado, "tornado mechanic fired"
    check_achievements(p)
    assert "gauntleted" in p.achievements, "Gauntleted achievement"
    # --- Zalcano: the pickaxe rule ---
    p.location = "prifddinas"
    p.combat = None
    do(p, "go mine")
    assert p.location == "zalcano_chamber", "zalcano's mine reachable"
    # without a pickaxe the stone shrugs steel off
    bare = maxed("Bare")
    for it in list(bare.inventory):
        if ITEMS.get(it, {}).get("tool") == "pickaxe":
            bare.take(it, bare.count(it))
    m = new_monster(Player(), "zalcano")
    m["cur"] = 10**9
    tot_bare = 0
    for _ in range(300):
        with contextlib.redirect_stdout(io.StringIO()):
            resolve_player_hit(bare, m)
    tot_bare = 10**9 - m["cur"]
    m2 = new_monster(Player(), "zalcano")
    m2["cur"] = 10**9
    for _ in range(300):
        with contextlib.redirect_stdout(io.StringIO()):
            resolve_player_hit(p, m2)  # p carries a bronze pickaxe
    tot_pick = 10**9 - m2["cur"]
    assert tot_pick > tot_bare * 1.5, (
        "pickaxe cracks Zalcano harder",
        f"pick {tot_pick} vs bare {tot_bare}",
    )
    # the kill pays mining xp
    mx0 = p.skills["mining"]
    won = kill(p, "zalcano")
    assert won and "zalcano" in p.bosses, "Zalcano slain"
    assert p.skills["mining"] - mx0 >= 1500, "kill pays mining xp"
    check_achievements(p)
    assert "stonebreaker" in p.achievements, "Stonebreaker achievement"


def test_crystal_crafting():
    c = Player("Singer")
    c.members = True
    c.skills["crafting"] = XP_TABLE[85]
    c.skills["attack"] = XP_TABLE[80]
    c.skills["defence"] = XP_TABLE[75]
    c.add("enhanced crystal weapon seed")
    c.add("crystal armour seed", 2)
    c.add("needle")
    c.add("thread", 3)  # thread is consumed per craft
    out = do(c, "craft blade of saeldor")
    assert c.has("blade of saeldor"), ("blade of saeldor crafted", out[:150])
    do(c, "craft crystal body")
    do(c, "craft crystal legs")
    assert c.has("crystal body") and c.has("crystal legs"), "crystal armour crafted"
    out = do(c, "equip blade of saeldor")
    assert c.equipment.get("weapon") == "blade of saeldor", ("blade equips at 80 attack", out[:120])


def test_goal_rungs_hub():
    assert TRAVEL_HUBS.get("prifddinas") == "prifddinas", "prifddinas is a travel hub"
    q = maxed("Ladder")
    for k in ALL_QUESTS:
        q.quests[k] = "complete"
    q.quests["song_of_the_elves"] = "not_started"
    q.barrows_loots = 3
    q.add("rune defender")
    q.kills = 500
    q.slayer_points = 5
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
    ]
    g = next_goal(q)
    assert "SONG OF THE ELVES" in g, ("goal points at Song of the Elves", g)
    q.quests["song_of_the_elves"] = "complete"
    g = next_goal(q)
    assert "GAUNTLET" in g, ("then the Gauntlet", g)
