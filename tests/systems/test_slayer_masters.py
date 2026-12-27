"""Slayer masters: who they talk to, what they assign, streaks and the points shop."""

from __future__ import annotations

import random

from helpers import best_hit, kitted, output, set_levels, wear

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS, TURAEL_TARGETS, cmd_slayerbuy


def test_turael_takes_anyone():
    t = Player("Fresh")
    t.members = True
    t.location = "taverley"
    output(cmd_talk, t, "")
    assert t.slayer_task is not None and t.slayer_task.monster in TURAEL_TARGETS, (
        "turael assigns to anyone"
    )


def test_duradel_takes_the_best():
    d = Player("Soft")
    d.members = True
    d.location = "brimhaven"
    out = output(cmd_talk, d, "")
    assert "combat 100" in out and d.slayer_task is None, f"duradel refuses the soft: {out}"
    set_levels(d, 99)

    output(cmd_talk, d, "")
    assert d.slayer_task is not None and d.slayer_task.monster in DURADEL_TARGETS, (
        f"duradel assigns to the worthy: {d.slayer_task}"
    )

    lowslay = Player("LowSlay")
    lowslay.members = True
    set_levels(lowslay, 99)

    lowslay.skills["slayer"] = XP_TABLE[20]
    lowslay.location = "brimhaven"
    out = output(cmd_talk, lowslay, "")
    assert "slayer 50" in out, f"duradel also demands slayer 50: {out}"


def test_nothing_above_your_level_is_assigned():
    v = Player("Vann")
    v.members = True
    v.skills["slayer"] = XP_TABLE[10]
    v.location = "edgeville"
    ok = True
    random.seed(7)
    for _ in range(25):
        v.slayer_task = None
        output(cmd_talk, v, "")
        mon = v.slayer_task.monster
        if MONSTERS[mon].get("slayer_req", 0) > 10:
            ok = False
            break
    assert ok, "assignments respect slayer level"


def test_a_streak_pays_more():
    s = Player("Streaker")
    s.members = True
    s.slayer_points = 0
    pts_log = []
    for _i in range(1, 11):
        s.slayer_task = SlayerTask(monster="cow", amount=1, remaining=1)
        before = s.slayer_points
        output(on_kill, s, "cow")
        pts_log.append(s.slayer_points - before)
    assert s.task_streak == 10, f"streak counts: {s.task_streak}"
    assert pts_log[4] == pts_log[0] * 3, f"5th task pays x3: {pts_log}"
    assert pts_log[9] == pts_log[0] * 5, f"10th task pays x5: {pts_log}"
    assert "taskmaster" in earned_achievements(s), "taskmaster achievement"
    # skip resets
    s.location = "edgeville"
    s.slayer_task = SlayerTask(monster="cow", amount=5, remaining=5)
    s.slayer_points = 50
    output(cmd_slayerbuy, s, "skip")
    assert s.task_streak == 0, "skip resets the streak"


def test_points_buy_a_shield():
    s = Player("Buyer")
    s.members, s.location = True, "edgeville"
    s.slayer_points = 50
    output(cmd_slayerbuy, s, "mirror")
    assert s.has("mirror shield") and s.slayer_points == 35, "mirror shield purchasable"


def test_the_streak_is_saved():
    h = Player("Streaker")
    h.task_streak = 4
    h2 = deserialize(serialize(h))
    assert h2.task_streak == h.task_streak, "streak serialized"
    old = deserialize({k: v for k, v in serialize(h).items() if k != "task_streak"})
    assert old.task_streak == 0, "old saves default streak 0"


def test_what_points_buy():
    p = kitted("edgeville", 80)
    p.slayer_points = 100
    out = output(cmd_slayerbuy, p, "")
    assert "slayer helmet" in out, f"rewards list shows: {out}"
    output(cmd_slayerbuy, p, "helmet")
    assert p.has("slayer helmet") and p.slayer_points == 40, "helmet bought"
    xp0 = p.skills["slayer"]
    output(cmd_slayerbuy, p, "tome")
    assert p.skills["slayer"] - xp0 == 2500 * XP_RATE, "tome grants xp"
    p.slayer_task = SlayerTask(monster="cow", amount=10, remaining=10)
    output(cmd_slayerbuy, p, "skip")
    assert p.slayer_task is None, "skip clears task"
    out = output(cmd_slayerbuy, p, "helmet")
    assert "need 60" in out, f"insufficient points refused: {out}"


def test_the_slayer_helmet_hits_harder_on_a_task():
    p = kitted(level=80)
    wear(p, "slayer helmet")
    m, best = new_monster(Player(), "cow"), {}
    for task in (None, SlayerTask(monster="cow", amount=10, remaining=10)):
        p.slayer_task = task
        random.seed(0)
        best[task is not None] = best_hit(p, m)
    on, off = best[True], best[False]
    assert on > off, f"helmet boosts on-task max hit: {on} vs {off}"
