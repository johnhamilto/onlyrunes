"""The slayer superbosses: kraken, Cerberus, the smoke devil, the sire, Dusk and Dawn."""

from __future__ import annotations

import pytest
from helpers import champion, do, fight, output, set_levels, wear

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, ITEMS, MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.turns import monster_turn
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
from onlyrunes.web.api import player_from_json, player_to_json

LAIRS = {
    "kraken": ("kraken_cove", 87),
    "cerberus": ("cerberus_lair", 91),
    "thermonuclear smoke devil": ("smoke_dungeon", 93),
    "abyssal sire": ("abyssal_nexus", 85),
    "grotesque guardians": ("tower_roof", 75),
}


@pytest.mark.parametrize("boss", LAIRS)
def test_a_lair_exists_and_needs_the_level(boss):
    rm, req = LAIRS[boss]
    assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    lo = Player("Low")
    lo.members, lo.location = True, rm
    lo.skills["slayer"] = XP_TABLE[req - 1]
    out = output(cmd_fight, lo, boss)
    assert str(req) in out and lo.combat is None, f"{boss} refused at slayer {req - 1}: {out}"


def _boss(name):
    return MONSTERS[name] | {"name": name, "cur": MONSTERS[name]["hp"]}


def test_the_kraken_is_open_to_magic():
    rexlike = MONSTERS["kraken"]
    assert rexlike["dbonus"]["slash"] >= 200 and rexlike["dbonus"]["magic"] < 20, (
        "kraken walls melee, opens to magic"
    )
    pk = champion("magic", "kraken_cove")
    wear(pk, "trident of the seas")
    won, tk = fight(pk, "kraken", pray="magic")
    assert won, f"kraken falls to the trident: turns={tk}"


def test_the_trident_needs_no_runes():
    pt = Player("Naked")
    pt.members = True
    pt.skills["magic"] = XP_TABLE[99]
    pt.add("trident of the seas")
    output(pt.equip_item, "trident of the seas", True)
    do(pt, "style magic")
    pt.add("blood rune", 10)
    runes0 = pt.count("blood rune")
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    atk = player_attack(pt, dummy)
    assert atk is not None and pt.count("blood rune") == runes0 and atk[3] == 22, (
        f"trident casts without runes (max 22): {atk}"
    )
    pt.skills["hitpoints"] = XP_TABLE[60]
    pt.add("occult necklace")
    output(pt.equip_item, "occult necklace", True)
    atk = player_attack(pt, dummy)
    assert atk[3] == 24, f"occult raises the trident to 24: {atk}"


def test_cerberus_summons_souls():
    mon, pc = _boss("cerberus"), champion()
    souls = 0
    for _i in range(12):
        pc.hp = pc.max_hp
        pc.prayer_points = 99
        out = output(monster_turn, pc, mon)
        if "SUMMONED SOULS" in out:
            souls += 1
    assert souls == 3, f"souls come every fourth turn: {souls}"
    pc2 = champion()
    pc2.location = "cerberus_lair"
    won, tc = fight(pc2, "cerberus", pray="melee")
    assert won, f"cerberus beaten: turns={tc}"


def test_the_crystals_of_cerberus_make_boots():
    seen = set()
    pd = champion()
    for _ in range(400):
        out = output(_roll_drops, pd, MONSTERS["cerberus"])
        for c in ("primordial crystal", "pegasian crystal", "eternal crystal"):
            if c in out:
                seen.add(c)
    assert len(seen) == 3, f"all three crystals drop: {seen}"
    pb = champion()
    pb.add("primordial crystal")
    pb.add("needle")
    pb.add("thread", 5)
    out = output(cmd_craft, pb, "primordial boots")
    assert pb.has("primordial boots"), f"crystal forges the boots: {out}"
    assert ITEMS["primordial boots"]["equip"]["str"] == 5, "primordial boots pack +5 strength"


def test_the_smoke_never_misses():
    mon, pth = _boss("thermonuclear smoke devil"), champion()
    pth.active_prayers = []
    landed = 0
    for _ in range(30):
        pth.hp = pth.max_hp
        output(monster_turn, pth, mon)
        if pth.hp < pth.max_hp:
            landed += 1
    assert landed == 30, f"the smoke never misses: {landed}"
    pth2 = champion()
    pth2.location = "smoke_dungeon"
    won, tt = fight(pth2, "thermonuclear", pray="magic")
    assert won, f"thermy beaten: turns={tt}"


def test_the_abyssal_sire():
    ps = champion()
    do(ps, "style stab")
    ps.location = "abyssal_nexus"
    won, ts = fight(ps, "abyssal sire", pray="melee")
    assert won, f"the sire beaten: turns={ts}"
    table = [d[0] for d in MONSTERS["abyssal sire"]["drops"]]
    assert all(x in table for x in ("abyssal whip", "abyssal dagger", "abyssal bludgeon")), (
        "whip, dagger and bludgeon on the table"
    )


def test_the_bludgeon_takes_both_hands():
    pw = champion()
    pw.add("abyssal bludgeon")
    output(pw.equip_item, "abyssal bludgeon", True)
    assert (
        pw.equipment.get("shield") is None and pw.equipment.get("weapon") == "abyssal bludgeon"
    ), "bludgeon takes both hands"


def test_dawn_rises_after_dusk():
    pg = champion()
    do(pg, "style crush")
    pg.location = "tower_roof"
    do(pg, "fight grotesque")
    n = 0
    rose = False
    while pg.combat is not None and pg.hp > 0 and n < 600:
        n += 1
        pg.prayer_points = pg.prayer_max()
        if not pg.prayer_protects("melee"):
            do(pg, "pray protect from melee")
            continue
        if pg.hp < 62 and pg.has("shark"):
            do(pg, "eat shark")
            continue
        out = do(pg, "attack")
        if "DAWN takes wing" in out:
            rose = True
    assert pg.hp > 0 and pg.combat is None, "the guardians beaten"
    assert rose, "dusk shattered, dawn rose"


def test_all_five_are_an_achievement():
    pach = Player("Ach")
    pach.bosses = list(LAIRS)
    assert "apex_slayer" in earned_achievements(pach), "apex predator (direct)"
    reloaded = player_from_json(player_to_json(pach))
    assert "apex_slayer" in earned_achievements(reloaded), "apex predator achievement"


def test_duradel_assigns_their_kin():
    assert "hellhound" in DURADEL_TARGETS and "smoke devil" in DURADEL_TARGETS, (
        "hellhound + smoke devil on duradel's list"
    )


def test_the_goals_that_lead_to_them():
    q = Player("Ladder")
    q.members = True
    q.kills = 500
    set_levels(q, 99)

    for k in ALL_QUESTS:
        q.quests[k] = "complete"
    q.barrows_loots = 3
    q.add("rune defender")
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
    ]
    g = next_goal(q)
    assert "five lairs" in g, f"slayer 99 sees the five lairs: {g}"
    q.bosses += [
        "kraken",
        "cerberus",
        "abyssal sire",
        "grotesque guardians",
        "thermonuclear smoke devil",
        "vorkath",
        "crystalline hunllef",
    ]
    g = next_goal(q)
    assert "INFERNO" in g, f"then the inferno: {g}"


def test_the_spoils_are_saved():
    pz = champion()
    pz.add("trident of the seas")
    pz.add("occult necklace")
    pz.bosses = ["kraken"]
    blob = player_to_json(pz)
    pz2 = player_from_json(blob)
    assert (
        pz2.has("trident of the seas") and pz2.has("occult necklace") and "kraken" in pz2.bosses
    ), "spoils survive the save"
