"""Morytania completion: Phasmatys + Ectofuntus, Fenkenstrain e2e,
cave horrors + black mask, and THE NIGHTMARE (phases, spores, staff)."""

import contextlib
import io
import random

from onlyrunes.content.morytania.canifis import cmd_worship
from onlyrunes.content.morytania.nightmare import _nightmare_spores
from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ALL_QUESTS,
    BATCHABLE,
    BOSS_TURN,
    ITEMS,
    MONSTERS,
    REGIONS,
    ROOMS,
    TRAVEL_HUBS,
)
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS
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
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 400:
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
    run(
        dispatch,
        p,
        {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}[style],
    )
    p.add("shark", 800)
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
        if p.hp < 60 and p.has("shark"):
            run(dispatch, p, "eat shark")
            continue
        run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n


def test_morytania():
    for rm in (
        "port_phasmatys",
        "fenkenstrain_castle",
        "mos_le_harmless",
        "harmless_caves",
        "slepe",
        "nightmare_arena",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Morytania", f"{rm} in Morytania"
    assert (
        ROOMS["canifis"]["exits"].get("east") == "port_phasmatys"
        and ROOMS["canifis"]["exits"].get("north") == "fenkenstrain_castle"
    ), "canifis roads"
    assert TRAVEL_HUBS.get("phasmatys") == "port_phasmatys", "phasmatys hub"
    pe = fresh_max()
    pe.location = "lumbridge_castle"
    out = run(cmd_worship, pe, "")
    assert "Phasmatys" in out, ("no ectofuntus outside phasmatys", out)
    pe.location = "port_phasmatys"
    pe.add("dragon bones", 5)
    xp0 = pe.skills["prayer"]
    out = run(cmd_worship, pe, "dragon bones")
    gained = pe.skills["prayer"] - xp0
    bury_xp = ITEMS["dragon bones"]["bury"][1] * XP_RATE
    assert (
        gained == int(bury_xp * 2.5)
        or gained == int(ITEMS["dragon bones"]["bury"][1] * 2.5) * XP_RATE
    ), ("worship beats burial 2.5x", f"gained={gained} bury={bury_xp}")
    assert pe.count("dragon bones") == 4, "one bone consumed"
    out = do(pe, "worship all")
    assert pe.count("dragon bones") == 0, ("worship batches", out)
    assert "worship" in BATCHABLE, "worship is batchable"
    pf = fresh_max()
    pf.quests.pop("fenkenstrain", None)
    pf.location = "fenkenstrain_castle"
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "parts", ("doctor starts the quest", out)
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "parts", ("refused without materials", out)
    pf.add("big bones", 5)
    pf.add("needle")
    pf.add("thread")
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "creature" and "the experiment" in room_monsters(
        pf, "fenkenstrain_castle"
    ), ("creature stitched and loose", out)
    # save/load mid-stage: the creature derives from quest state, no respawn code
    blob = player_to_json(pf)
    pf = player_from_json(blob)
    assert (
        "the experiment" in room_monsters(pf, "fenkenstrain_castle")
        and "the experiment" not in ROOMS["fenkenstrain_castle"]["monsters"]
    ), "creature respawns on load"
    won, _ = fight(pf, "the experiment")
    assert won and quest_stage(pf, "fenkenstrain") == "loose", "creature contained"
    qp0 = quest_points(pf)
    out = do(pf, "talk")
    assert (
        quest_stage(pf, "fenkenstrain") == "complete"
        and quest_points(pf) == qp0 + 1
        and pf.has("ring of charos")
    ), ("quest complete +1 QP", out)
    m = MONSTERS["experiment"]
    assert m["hp"] == 100 and m["max_hit"] == 3, "experiments are xp pinatas"
    lo = Player("Low")
    lo.members = True
    lo.skills["slayer"] = XP_TABLE[57]
    lo.location = "harmless_caves"
    out = run(cmd_fight, lo, "cave horror")
    assert "58" in out and lo.combat is None, ("slayer 57 refused", out)
    seen = False
    pd = fresh_max()
    for _ in range(600):
        out = run(_roll_drops, pd, MONSTERS["cave horror"])
        if "black mask" in out:
            seen = True
            break
    assert seen, "black mask drops"
    # ferocity: mask matches the slayer helmet on-task
    pm = fresh_max()
    pm.add("black mask")
    run(pm.equip_item, "black mask", True)
    pm.slayer_task = SlayerTask(monster="cave horror", amount=10, remaining=10)
    mon = dict(MONSTERS["cave horror"])
    mon["name"] = "cave horror"
    mon["cur"] = mon["hp"]
    dmg_mask = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        run(resolve_player_hit, pm, mon)
        dmg_mask += mon["hp"] - mon["cur"]
    pm.equipment["head"] = None
    dmg_bare = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        run(resolve_player_hit, pm, mon)
        dmg_bare += mon["hp"] - mon["cur"]
    assert dmg_mask > dmg_bare * 1.05, (
        "black mask ferocity on task",
        f"mask={dmg_mask} bare={dmg_bare}",
    )
    assert "cave horror" in DURADEL_TARGETS, "cave horror on duradel's list"
    ps = fresh_max("magic")
    ps.add("blood rune", 500)
    ps.add("air rune", 500)
    ps.add("fire rune", 500)
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    base = player_attack(ps, dummy)
    ps.add("nightmare staff")
    run(ps.equip_item, "nightmare staff", True)
    boosted = player_attack(ps, dummy)
    assert base[3] >= 21 and boosted[3] == base[3] + 2, (
        "mdmg raises the spell cap (+2 from the nightmare staff)",
        f"base={base[3]} staff={boosted[3]}",
    )
    mon = dict(MONSTERS["the nightmare"])
    mon["name"] = "the nightmare"
    mon["cur"] = 190
    pn = fresh_max()
    pn.hp = pn.max_hp
    out = run(BOSS_TURN["the nightmare"], pn, mon)
    assert mon["cur"] == 230 and mon.get("night_p2") and "drinks" in out.lower(), (
        "sleepwalkers feed her at 200",
        out,
    )
    mon["cur"] = 90
    out = run(BOSS_TURN["the nightmare"], pn, mon)
    assert mon["cur"] == 130 and mon.get("night_p3"), "and again at 100"
    mon["cur"] = 80
    out = run(BOSS_TURN["the nightmare"], pn, mon)
    assert mon["cur"] <= 80 or "drinks" not in out.lower(), "no third feast"
    # spores freeze
    orig = random.random
    random.random = lambda: 0.1
    pn.frozen = False
    run(_nightmare_spores, pn, mon, 5)
    random.random = orig
    assert pn.frozen is True, "spores bring sleep"
    pn.frozen = False
    # the full fight: crush melee + protect magic
    pk = fresh_max()
    run(dispatch, pk, "style crush")
    pk.quests["fenkenstrain"] = "complete"
    pk.location = "nightmare_arena"
    won, turns = fight(pk, "nightmare", style_pray="magic")
    assert won, ("the nightmare falls to crush", f"turns={turns}")
    assert "the nightmare" in pk.bosses and "dreamless" in earned_achievements(pk), (
        "boss logged + achievement"
    )
    q = Player("Ladder")
    q.members = True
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
        "dagannoth rex",
        "dagannoth prime",
        "dagannoth supreme",
    ]
    g = next_goal(q)
    assert "NIGHTMARE" in g, ("nightmare rung after the kings", g)
    q.bosses += ["the nightmare"]
    g = next_goal(q)
    assert "WARLORDS" in g, ("then the warlords", g)
    q.bosses += [
        "callisto",
        "venenatis",
        "vet'ion",
        "corporeal beast",
        "vorkath",
        "crystalline hunllef",
    ]
    g = next_goal(q)
    assert "INFERNO" in g, ("then the inferno", g)
    pz = fresh_max()
    pz.quests["fenkenstrain"] = "parts"
    pz.add("black mask")
    blob = player_to_json(pz)
    pz2 = player_from_json(blob)
    assert pz2.quests.get("fenkenstrain") == "parts" and pz2.has("black mask"), (
        "stage + mask survive"
    )
    j = Player("J")
    out = run(cmd_quests, j, "")
    assert "Creature of Fenkenstrain" in out and "start: Dr Fenkenstrain" in out, (
        "journal lists fenkenstrain"
    )
