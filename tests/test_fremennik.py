"""Fremennik Province: the Trials quest end-to-end, Waterbirth lock,
rock crabs, the three Dagannoth Kings (style walls, snipes, drops, rings),
the dragon axe, and serialization."""

import contextlib
import io

from onlyrunes.content.fremennik.rellekka import _FREM_NAMES
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BOSS_TURN,
    ITEMS,
    MONSTERS,
    REGIONS,
    ROOMS,
    SHOPS,
    SPELLS,
    TRAVEL_HUBS,
)
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.fight import start_combat
from onlyrunes.systems.combat.formulas import accuracy, style_atk_bonus
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import cmd_achievements, earned_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
from onlyrunes.systems.skills.tools import gather_chance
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
        p.add(p.equipment["ammo"], 10000)
    if style == "magic":
        for r in (
            "air rune",
            "water rune",
            "earth rune",
            "fire rune",
            "mind rune",
            "chaos rune",
            "death rune",
            "blood rune",
        ):
            p.add(r, 5000)
    run(
        dispatch,
        p,
        {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}[style],
    )
    p.add("swordfish", 2000)
    return p


def fight(p, mname, style_pray=None, max_turns=600):
    food0 = p.count("swordfish")
    run(dispatch, p, f"fight {mname}")
    n = 0
    while p.combat is not None and p.hp > 0 and n < max_turns:
        n += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()
        if style_pray and not p.prayer_protects(style_pray):
            nm = {"ranged": "missiles"}.get(style_pray, style_pray)
            run(dispatch, p, f"pray protect from {nm}")
            if not p.prayer_protects(style_pray):
                run(dispatch, p, "attack")
            continue
        if p.hp < 60 and p.has("swordfish"):
            run(dispatch, p, "eat swordfish")
        else:
            run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n, food0 - p.count("swordfish")


def acc_vs(style_bonus, dbonus):
    return accuracy((99 + 9) * (style_bonus + 64), (rex["defence"] + 9) * (dbonus + 64))


def spy(level, req):
    recorded.append(level)
    return orig(level, req)


def test_fremennik():
    global orig, recorded, rex
    for rm in (
        "rellekka",
        "rock_crab_coast",
        "neitiznot",
        "waterbirth_island",
        "waterbirth_dungeon",
        "dks_lair",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Fremennik", f"{rm} in Fremennik region"
    assert ROOMS["seers_village"]["exits"].get("north") == "rellekka", "seers' road north"
    assert TRAVEL_HUBS.get("rellekka") == "rellekka", "rellekka travel hub"
    assert "dagannoth" in DURADEL_TARGETS, "dagannoth on duradel's list"
    assert "helm of neitiznot" in SHOPS["neitiznot"], "neitiznot shop sells the helm"
    p = fresh_max()
    p.location = "rellekka"
    out = run(cmd_go, p, "sail")
    assert p.location == "rellekka" and "Fremennik Trials" in out, ("sail refused pre-quest", out)
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "hunt", ("quest starts at hunt", out)
    assert "the draugen" in room_monsters(p, "rock_crab_coast"), "draugen spawned on the coast"
    # save/load mid-hunt: the draugen derives from quest state, no respawn code
    blob = player_to_json(p)
    p = player_from_json(blob)
    assert (
        "the draugen" in room_monsters(p, "rock_crab_coast")
        and "the draugen" not in ROOMS["rock_crab_coast"]["monsters"]
    ), "draugen respawns on load"
    p.location = "rock_crab_coast"
    won, _, _ = fight(p, "the draugen")
    assert won and quest_stage(p, "fremennik_trials") == "hunted", "draugen slain"
    assert "the draugen" not in room_monsters(p, "rock_crab_coast"), "draugen despawned"
    p.location = "rellekka"
    do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "lyre", "song trial assigned"
    out = do(p, "talk olaf")
    assert "maple" in out.lower() and not p.has("lyre"), ("olaf refuses without materials", out)
    p.add("maple logs")
    p.add("ball of wool", 2)
    out = do(p, "talk olaf")
    assert (
        p.has("lyre")
        and not p.has("maple logs")
        and p.count("ball of wool") == 0
        and quest_stage(p, "fremennik_trials") == "song"
    ), ("lyre crafted, mats consumed", out)
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "feast", ("performance moves to feast", out)
    stash = p.count("swordfish")
    p.take("swordfish", stash)  # pockets empty for the refusal check
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "feast", (
        "feast refused without fish (fish kept)",
        out,
    )
    p.add("swordfish", stash)
    qp0 = quest_points(p)
    xp0 = p.skills["fishing"]
    fish0 = p.count("swordfish")
    out = do(p, "talk brundt")
    assert quest_stage(p, "fremennik_trials") == "complete", ("trials complete", out)
    assert quest_points(p) == qp0 + 3, "3 quest points"
    assert p.skills["fishing"] > xp0, "xp awarded"
    assert p.count("swordfish") == fish0 - 3, "exactly 3 swordfish eaten"
    assert any(n.upper() in out for n in _FREM_NAMES), ("fremennik name announced", out[-300:])
    out = run(cmd_go, p, "sail")
    assert p.location == "waterbirth_island", ("waterbirth open after trials", out)
    settle(p)
    q = Player("Ladder")
    q.members = True
    out = run(cmd_quests, q, "")
    assert "Fremennik Trials" in out, "journal lists the trials"
    assert "start: Brundt the Chieftain" in out, "journal shows the start hint"
    q.kills = 500
    for s in SKILLS:
        q.skills[s] = XP_TABLE[85]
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
    ]
    g = next_goal(q)
    assert "Waterbirth" in g, ("goal points at the Kings", g)
    q.bosses += [
        "dagannoth rex",
        "dagannoth prime",
        "dagannoth supreme",
        "tzkal-zuk",
        "the nightmare",
        "callisto",
        "venenatis",
        "vet'ion",
        "corporeal beast",
        "vorkath",
        "crystalline hunllef",
        "nex",
        "verzik vitur",
    ]
    q.quests["theatre_of_blood"] = "complete"
    g = next_goal(q)
    assert "99" in g, ("then the 99 chase", g)
    m = MONSTERS["rock crab"]
    assert m["hp"] == 50 and m["max_hit"] == 1, "crab stats (hp 50, maxhit 1)"
    lo = Player("Low")
    lo.members = True
    lo.location = "rock_crab_coast"
    won, _, _ = fight(lo, "rock crab", max_turns=300)
    assert won, ("fresh character can farm crabs", f"hp={lo.hp}")
    # accuracy vs Rex: slash (walled) vs magic (open door)
    rex = MONSTERS["dagannoth rex"]
    pm = fresh_max("melee")
    atk_roll = (99 + 9) * (style_atk_bonus(pm) + 64) if hasattr(a, "_style_atk_bonus") else None
    walled = acc_vs(90, rex["dbonus"]["slash"])
    open_ = acc_vs(20, rex["dbonus"]["magic"])
    assert open_ > walled * 1.8, (
        "magic doorway >> melee wall vs Rex",
        f"open={open_:.2f} walled={walled:.2f}",
    )
    sup = MONSTERS["dagannoth supreme"]
    assert sup["dbonus"]["slash"] < 30 and sup["dbonus"]["ranged"] >= 200, "supreme open to melee"
    pri = MONSTERS["dagannoth prime"]
    assert pri["dbonus"]["ranged"] < 30 and pri["dbonus"]["magic"] >= 200, "prime open to ranged"
    pmw = fresh_max("magic")
    assert pmw.autocast == "fire wave", ("style magic auto-picks the best spell", pmw.autocast)
    assert SPELLS["fire wave"]["max"] == 20, "fire wave caps at 20"
    assert "blood rune" in SHOPS["rune"], "blood runes purchasable"
    low = Player("Low2")
    run(dispatch, low, "style magic")
    assert low.autocast == "wind strike", ("level-1 mage keeps wind strike", low.autocast)
    p7 = fresh_max()
    p7.hp = p7.max_hp
    m7 = start_combat if False else None
    mon = dict(MONSTERS["dagannoth rex"])
    mon["name"] = "dagannoth rex"
    mon["cur"] = mon["hp"]
    snipes = blocks = 0
    p7.active_prayers = ["protect from magic", "protect from missiles", "protect from melee"]
    for _ in range(300):
        p7.hp = p7.max_hp
        p7.prayer_points = 99
        out = run(BOSS_TURN["dagannoth rex"], p7, mon)
        if "REX barrels" in out or "PRIME rears" in out or "SUPREME wheels" in out:
            snipes += 1
            if "turns the ambush aside" in out:
                blocks += 1
    assert 30 <= snipes <= 110, ("snipes fire (~22%)", str(snipes))
    assert blocks == snipes, ("matching prayer blocks every snipe", f"{blocks}/{snipes}")
    p7.active_prayers = []
    raw = 0
    for _ in range(200):
        p7.hp = p7.max_hp
        out = run(BOSS_TURN["dagannoth rex"], p7, mon)
        if "strikes from nowhere" in out:
            raw += 1
    assert raw > 5, ("unprayed snipes deal damage", str(raw))
    kills = {}
    # Rex: magic gear, pray melee
    pk = fresh_max("magic")
    pk.quests["fremennik_trials"] = "complete"
    pk.location = "dks_lair"
    won, turns, food = fight(pk, "dagannoth rex", style_pray="melee")
    kills["rex"] = (won, turns, food)
    assert won, ("Rex falls to magic", str(kills["rex"]))
    assert turns < 200, ("Rex dies in a reasonable fight (waves)", str(turns))
    # Prime: ranged gear, pray magic
    pk2 = fresh_max("ranged")
    pk2.quests["fremennik_trials"] = "complete"
    pk2.location = "dks_lair"
    won, turns, food = fight(pk2, "dagannoth prime", style_pray="magic")
    kills["prime"] = (won, turns, food)
    assert won, ("Prime falls to arrows", str(kills["prime"]))
    # Supreme: melee gear, pray missiles
    pk3 = fresh_max("melee")
    pk3.quests["fremennik_trials"] = "complete"
    pk3.location = "dks_lair"
    won, turns, food = fight(pk3, "dagannoth supreme", style_pray="ranged")
    kills["supreme"] = (won, turns, food)
    assert won, ("Supreme falls to steel", str(kills["supreme"]))
    pk.bosses = ["dagannoth rex", "dagannoth prime", "dagannoth supreme"]
    got = run(cmd_achievements, pk, "") if hasattr(a, "cmd_achievements") else ""
    assert "king_slayer" in earned_achievements(pk), "Kingsbane achievement"
    seen = set()
    pd = fresh_max()
    for _ in range(400):
        out = run(_roll_drops, pd, MONSTERS["dagannoth rex"])
        for it in ("berserker ring", "warrior ring", "dragon axe"):
            if it in out:
                seen.add(it)
    assert {"berserker ring", "warrior ring"} <= seen, (
        "rex ring/axe drops appear over 400 kills",
        str(seen),
    )
    assert ITEMS["berserker ring"]["equip"]["str"] == 4, "berserker ring is a strength ring"
    assert ITEMS["dagannoth bones"].get("bury", (None,))[0] == "prayer", (
        "dagannoth bones bury for prayer"
    )
    pr = fresh_max()
    pr.add("berserker ring")
    run(pr.equip_item, "berserker ring", True)
    assert pr.equipment.get("ring") == "berserker ring", "ring equips in ring slot"
    ph = fresh_max()
    ph.add("helm of neitiznot")
    ph.quests.pop("fremennik_trials", None)
    out = run(ph.equip_item, "helm of neitiznot", True)
    assert ph.equipment.get("head") != "helm of neitiznot", ("helm refused pre-quest", out)
    ph.quests["fremennik_trials"] = "complete"
    run(ph.equip_item, "helm of neitiznot", True)
    assert ph.equipment.get("head") == "helm of neitiznot", "helm worn post-quest"
    recorded = []
    orig = gather_chance
    gather_chance = spy
    pw = fresh_max()
    pw.location = "seers_village"
    run(pw.equip_item, pw.equipment["weapon"], True) if False else None
    for it in list(pw.inventory):
        pass
    run(cmd_chop, pw, "maple")
    base_lvl = recorded[-1]
    pw.add("dragon axe")
    run(cmd_chop, pw, "maple")
    daxe_lvl = recorded[-1]
    gather_chance = orig
    assert daxe_lvl == base_lvl + 3, (
        "dragon axe grants +3 effective levels",
        f"{base_lvl} -> {daxe_lvl}",
    )
    ps = fresh_max()
    ps.quests["fremennik_trials"] = "complete"
    ps.add("seers ring")
    ps.bosses = ["dagannoth rex"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert (
        ps2.quests.get("fremennik_trials") == "complete"
        and ps2.has("seers ring")
        and "dagannoth rex" in ps2.bosses
    ), "quest + ring + boss survive save"
