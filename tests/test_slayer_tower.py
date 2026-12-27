"""Slayer Tower & overhaul: gates, counter-gear, finisher, masters, streaks."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS, TURAEL_TARGETS, cmd_slayerbuy
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 400:
        guard += 1
        run(dispatch, pl, "attack")


def test_tower_wiring():
    assert (ROOMS["canifis"]["exits"].get("tower")
          == "slayer_tower_1"), "tower off canifis"
    for rm in ("slayer_tower_1", "slayer_tower_2", "slayer_tower_3"):
        assert (ROOMS[rm].get("hostile")
              and REGIONS.get(rm) == "Morytania"), f"{rm} hostile + region"


def test_slayer_level_gates():
    p = Player("Novice")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[90]
    p.skills["slayer"] = XP_TABLE[10]
    p.hp = p.max_hp
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    p.add("swordfish", 500)
    p.location = "slayer_tower_3"
    out = run(cmd_fight, p, "abyssal demon")
    assert "slayer level 85" in out and p.combat is None, ("abyssal gated at 85", out)
    out = run(cmd_fight, p, "gargoyle")
    assert "slayer level 75" in out, ("gargoyle gated at 75", out)
    clean = True
    for _ in range(40):
        p.location = "slayer_tower_2"
        p.combat = None
        run(cmd_go, p, "up")
        if p.combat is not None:
            clean = False
            break
    assert clean, "no ambush by ungated horrors"
    # --- counter-gear ---
    p.skills["slayer"] = XP_TABLE[90]
    # banshee scream vs earmuffs
    b = new_monster(Player(), "banshee")
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, b)
        if "SCREAM" in buf:
            break
    assert ("SCREAM" in buf
          and p.stat_drain.get("attack", 0) > 0), "banshee screams bare-headed"
    p.add("earmuffs")
    run(p.equip_item, "earmuffs", True)
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, b)
    assert ("SCREAM" not in buf
          and not p.stat_drain), "earmuffs block the scream"
    # basilisk gaze vs mirror shield
    bas = new_monster(Player(), "basilisk")
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, bas)
        if "gaze" in buf:
            break
    assert "gaze" in buf, "basilisk gaze drains"
    p.add("mirror shield")
    run(p.equip_item, "mirror shield", True)
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, bas)
    assert "gaze" not in buf, "mirror shield reflects the gaze"
    # spectre stench vs slayer helmet
    sp = new_monster(Player(), "aberrant spectre")
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, sp)
        if "stench" in buf:
            break
    assert "stench" in buf, "spectre stench sears"
    p.add("slayer helmet")
    run(p.equip_item, "slayer helmet", True)
    p.stat_drain = {}
    buf = ""
    for _ in range(80):
        buf += run(resolve_monster_hit, p, sp)
    assert "stench" not in buf, "slayer helm seals out the stench"
    # --- gargoyle finisher ---
    g = new_monster(Player(), "gargoyle")
    g["cur"] = 1
    buf = ""
    for _ in range(60):
        buf += run(resolve_player_hit, p, g)
        if "knits back together" in buf:
            break
    assert ("knits back together" in buf
          and g["cur"] > 0), "gargoyle reforms without hammer"
    p.add("rock hammer")
    g["cur"] = 1
    won = False
    for _ in range(60):
        out = run(resolve_player_hit, p, g)
        if g["cur"] <= 0:
            won = True
            break
    assert won, "rock hammer finishes it"


def test_whip_source_moved():
    assert (not any(d[0] == "abyssal whip"
                  for d in MONSTERS["greater demon"]["drops"])), "greater demons lost the whip"
    assert (any(d[0] == "abyssal whip"
              for d in MONSTERS["abyssal demon"]["drops"])), "abyssal demons drop the whip"


def test_masters():
    t = Player("Fresh")
    t.members = True
    t.location = "taverley"
    run(cmd_talk, t, "")
    assert (t.slayer_task is not None
          and t.slayer_task["monster"] in TURAEL_TARGETS), "turael assigns to anyone"
    d = Player("Soft")
    d.members = True
    d.location = "brimhaven"
    out = run(cmd_talk, d, "")
    assert ("combat 100" in out
          and d.slayer_task is None), ("duradel refuses the soft", out)
    for s in SKILLS:
        d.skills[s] = XP_TABLE[99]
    run(cmd_talk, d, "")
    assert (d.slayer_task is not None
          and d.slayer_task["monster"] in DURADEL_TARGETS), ("duradel assigns to the worthy", str(d.slayer_task))
    lowslay = Player("LowSlay")
    lowslay.members = True
    for s in SKILLS:
        lowslay.skills[s] = XP_TABLE[99]
    lowslay.skills["slayer"] = XP_TABLE[20]
    lowslay.location = "brimhaven"
    out = run(cmd_talk, lowslay, "")
    assert "slayer 50" in out, ("duradel also demands slayer 50", out)
    # vannaka pool respects the player's slayer level too (no gated tasks)
    v = Player("Vann")
    v.members = True
    v.skills["slayer"] = XP_TABLE[10]
    v.location = "edgeville"
    ok = True
    for _ in range(25):
        v.slayer_task = None
        run(cmd_talk, v, "")
        mon = v.slayer_task["monster"]
        if MONSTERS[mon].get("slayer_req", 0) > 10:
            ok = False
            break
    assert ok, "assignments respect slayer level"
    # --- streaks ---
    s = Player("Streaker")
    s.members = True
    s.slayer_points = 0
    pts_log = []
    for i in range(1, 11):
        s.slayer_task = {"monster": "cow", "amount": 1, "remaining": 1}
        before = s.slayer_points
        run(on_kill, s, "cow")
        pts_log.append(s.slayer_points - before)
    assert s.task_streak == 10, ("streak counts", str(s.task_streak))
    assert pts_log[4] == pts_log[0] * 3, ("5th task pays x3", str(pts_log))
    assert pts_log[9] == pts_log[0] * 5, ("10th task pays x5", str(pts_log))
    assert "taskmaster" in earned_achievements(s), "taskmaster achievement"
    # skip resets
    s.location = "edgeville"
    s.slayer_task = {"monster": "cow", "amount": 5, "remaining": 5}
    s.slayer_points = 50
    run(cmd_slayerbuy, s, "skip")
    assert s.task_streak == 0, "skip resets the streak"
    # --- slayerbuy gear ---
    s.slayer_points = 50
    run(cmd_slayerbuy, s, "mirror")
    assert (s.has("mirror shield")
          and s.slayer_points == 35), "mirror shield purchasable"
    # --- a real tower hunt: duradel task done on-site ---
    h = Player("Hunter")
    h.members = True
    for s2 in SKILLS:
        h.skills[s2] = XP_TABLE[99]
    h.hp = h.max_hp
    for slot, item in best_gear_for_style("melee").items():
        h.add(item)
        run(h.equip_item, item, True)
    h.add("swordfish", 500)
    h.add("rock hammer")
    h.slayer_task = {"monster": "gargoyle", "amount": 3, "remaining": 3}
    h.location = "slayer_tower_2"
    run(cmd_go, h, "up")
    settle(h)
    guard = 0
    while h.slayer_task and h.slayer_task.get("remaining", 0) > 0 and guard < 40:
        guard += 1
        if h.combat is None:
            if h.hp < 60:
                run(dispatch, h, "eat swordfish")
            else:
                run(dispatch, h, "fight gargoyle")
        else:
            run(dispatch, h, "attack")
    assert (h.slayer_task is None
          and h.task_streak >= 1), ("gargoyle task completed in the tower", f"guard={guard}")
    # serialization
    h2 = deserialize(serialize(h))
    assert h2.task_streak == h.task_streak, "streak serialized"
    old = deserialize({k: v for k, v in serialize(h).items()
                         if k != "task_streak"})
    assert old.task_streak == 0, "old saves default streak 0"
