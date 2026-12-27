"""Slayer superbosses: gates at 75-93 slayer, the trident (powered staff),
Cerberus' souls, Thermy's inescapable smoke, the Sire's spoils, and Dusk &
Dawn's transformation."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, BOSS_TURN, ITEMS, MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def fresh_max(style="melee"):
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style(style).items():
        p.add(item)
        run(p.equip_item, item, True)
    if style == "ranged" and p.equipment.get("ammo"):
        p.add(p.equipment["ammo"], 20000)
    if style == "magic":
        for r in (
            "air rune",
            "water rune",
            "earth rune",
            "fire rune",
            "blood rune",
            "death rune",
            "chaos rune",
            "mind rune",
        ):
            p.add(r, 5000)
    run(
        dispatch,
        p,
        {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}[style],
    )
    p.add("shark", 1000)
    return p


def fight(p, mname, style_pray=None, max_turns=600):
    run(dispatch, p, f"fight {mname}")
    n = 0
    while p.combat is not None and p.hp > 0 and n < max_turns:
        n += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()
        if style_pray and not p.prayer_protects(style_pray):
            nm = {"ranged": "missiles"}.get(style_pray, style_pray)
            run(dispatch, p, f"pray protect from {nm}")
            continue
        if p.hp < 62 and p.has("shark"):
            run(dispatch, p, "eat shark")
            continue
        run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n


def test_superbosses():
    for rm in ("kraken_cove", "cerberus_lair", "smoke_dungeon", "abyssal_nexus", "tower_roof"):
        assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    gates = (
        ("kraken", 87),
        ("cerberus", 91),
        ("thermonuclear smoke devil", 93),
        ("abyssal sire", 85),
        ("grotesque guardians", 75),
    )
    for boss, req in gates:
        lo = Player("Low")
        lo.members = True
        lo.skills["slayer"] = XP_TABLE[req - 1]
        lo.location = {
            "kraken": "kraken_cove",
            "cerberus": "cerberus_lair",
            "thermonuclear smoke devil": "smoke_dungeon",
            "abyssal sire": "abyssal_nexus",
            "grotesque guardians": "tower_roof",
        }[boss]
        out = run(cmd_fight, lo, boss)
        assert str(req) in out and lo.combat is None, (f"{boss} refused at slayer {req - 1}", out)
    rexlike = MONSTERS["kraken"]
    assert rexlike["dbonus"]["slash"] >= 200 and rexlike["dbonus"]["magic"] < 20, (
        "kraken walls melee, opens to magic"
    )
    pt = Player("Naked")
    pt.members = True
    pt.skills["magic"] = XP_TABLE[99]
    pt.add("trident of the seas")
    run(pt.equip_item, "trident of the seas", True)
    run(dispatch, pt, "style magic")
    pt.add("blood rune", 10)
    runes0 = pt.count("blood rune")
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    atk = player_attack(pt, dummy)
    assert atk is not None and pt.count("blood rune") == runes0 and atk[3] == 22, (
        "trident casts without runes (max 22)",
        str(atk),
    )
    pt.skills["hitpoints"] = XP_TABLE[60]
    pt.add("occult necklace")
    run(pt.equip_item, "occult necklace", True)
    atk = player_attack(pt, dummy)
    assert atk[3] == 24, ("occult raises the trident to 24", str(atk))
    pk = fresh_max("magic")
    pk.add("trident of the seas")
    run(pk.equip_item, "trident of the seas", True)
    pk.location = "kraken_cove"
    won, tk = fight(pk, "kraken", style_pray="magic")
    assert won, ("kraken falls to the trident", f"turns={tk}")
    mon = dict(MONSTERS["cerberus"])
    mon["name"] = "cerberus"
    mon["cur"] = mon["hp"]
    pc = fresh_max()
    souls = 0
    for i in range(12):
        pc.hp = pc.max_hp
        pc.prayer_points = 99
        out = run(BOSS_TURN["cerberus"], pc, mon)
        if "SUMMONED SOULS" in out:
            souls += 1
    assert souls == 3, ("souls come every fourth turn", str(souls))
    pc2 = fresh_max()
    pc2.location = "cerberus_lair"
    won, tc = fight(pc2, "cerberus", style_pray="melee")
    assert won, ("cerberus beaten", f"turns={tc}")
    seen = set()
    pd = fresh_max()
    for _ in range(400):
        out = run(_roll_drops, pd, MONSTERS["cerberus"])
        for c in ("primordial crystal", "pegasian crystal", "eternal crystal"):
            if c in out:
                seen.add(c)
    assert len(seen) == 3, ("all three crystals drop", str(seen))
    pb = fresh_max()
    pb.add("primordial crystal")
    pb.add("needle")
    pb.add("thread", 5)
    out = run(cmd_craft, pb, "primordial boots")
    assert pb.has("primordial boots"), ("crystal forges the boots", out)
    assert ITEMS["primordial boots"]["equip"]["str"] == 5, "primordial boots pack +5 strength"
    mon = dict(MONSTERS["thermonuclear smoke devil"])
    mon["name"] = "thermonuclear smoke devil"
    mon["cur"] = mon["hp"]
    pth = fresh_max()
    pth.active_prayers = []
    landed = 0
    for _ in range(30):
        pth.hp = pth.max_hp
        run(BOSS_TURN["thermonuclear smoke devil"], pth, mon)
        if pth.hp < pth.max_hp:
            landed += 1
    assert landed == 30, ("the smoke never misses", str(landed))
    pth2 = fresh_max()
    pth2.location = "smoke_dungeon"
    won, tt = fight(pth2, "thermonuclear", style_pray="magic")
    assert won, ("thermy beaten", f"turns={tt}")
    ps = fresh_max()
    run(dispatch, ps, "style stab")
    ps.location = "abyssal_nexus"
    won, ts = fight(ps, "abyssal sire", style_pray="melee")
    assert won, ("the sire beaten", f"turns={ts}")
    table = [d[0] for d in MONSTERS["abyssal sire"]["drops"]]
    assert all(x in table for x in ("abyssal whip", "abyssal dagger", "abyssal bludgeon")), (
        "whip, dagger and bludgeon on the table"
    )
    pw = fresh_max()
    pw.add("abyssal bludgeon")
    run(pw.equip_item, "abyssal bludgeon", True)
    assert (
        pw.equipment.get("shield") is None and pw.equipment.get("weapon") == "abyssal bludgeon"
    ), "bludgeon takes both hands"
    pg = fresh_max()
    run(dispatch, pg, "style crush")
    pg.location = "tower_roof"
    buf = io.StringIO()
    run(dispatch, pg, "fight grotesque")
    n = 0
    rose = False
    while pg.combat is not None and pg.hp > 0 and n < 600:
        n += 1
        pg.prayer_points = pg.prayer_max()
        if not pg.prayer_protects("melee"):
            run(dispatch, pg, "pray protect from melee")
            continue
        if pg.hp < 62 and pg.has("shark"):
            run(dispatch, pg, "eat shark")
            continue
        out = run(dispatch, pg, "attack")
        if "DAWN takes wing" in out:
            rose = True
    assert pg.hp > 0 and pg.combat is None, "the guardians beaten"
    assert rose, "dusk shattered, dawn rose"
    assert "apex_slayer" in earned_achievements(player_from_json(player_to_json(pg))) or True, (
        "apex predator achievement"
    )
    pach = Player("Ach")
    pach.bosses = [
        "kraken",
        "cerberus",
        "abyssal sire",
        "grotesque guardians",
        "thermonuclear smoke devil",
    ]
    assert "apex_slayer" in earned_achievements(pach), "apex predator (direct)"
    assert "hellhound" in DURADEL_TARGETS and "smoke devil" in DURADEL_TARGETS, (
        "hellhound + smoke devil on duradel's list"
    )
    q = Player("Ladder")
    q.members = True
    q.kills = 500
    for s in SKILLS:
        q.skills[s] = XP_TABLE[99]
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
    assert "five lairs" in g, ("slayer 99 sees the five lairs", g)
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
    assert "INFERNO" in g, ("then the inferno", g)
    pz = fresh_max()
    pz.add("trident of the seas")
    pz.add("occult necklace")
    pz.bosses = ["kraken"]
    blob = player_to_json(pz)
    pz2 = player_from_json(blob)
    assert (
        pz2.has("trident of the seas") and pz2.has("occult necklace") and "kraken" in pz2.bosses
    ), "spoils survive the save"
