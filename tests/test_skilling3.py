"""Skilling expansion 3: high RC altars, wilderness agility, slayer rewards."""

import contextlib
import io
import random

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.skills.agility import cmd_agility
from onlyrunes.systems.skills.runecraft import cmd_craftrune
from onlyrunes.systems.skills.slayer import cmd_slayerbuy
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def max_hit_sample(task):
    p.slayer_task = task
    random.seed(0)
    best = 0
    for _ in range(300):
        m["cur"] = m["hp"]
        buf = run(resolve_player_hit, p, m)
        if "for" in buf and "glances" not in buf:
            try:
                best = max(best, int(buf.split("for ")[1].split("!")[0]))
            except Exception:
                pass
    return best


def test_skilling3():
    global m, p
    p = Player("Tester")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[80]
    p.hp = p.max_hp
    p.members = True
    # --- high RC altars ---
    for hub, ex, rune in [("brimhaven", "altar", "nature rune"), ("catherby", "islet", "law rune")]:
        p.location = hub
        p.add("rune essence", 10)
        run(cmd_go, p, ex)
        run(cmd_craftrune, p, "")
        assert p.has(rune), f"{rune} craftable"
    p.location = "chaos_temple"
    p.add("rune essence", 5)
    run(cmd_craftrune, p, "")
    assert p.has("chaos rune"), "chaos runes at chaos temple"
    q = Player("Fresh")
    q.members = True
    q.location = "paterdomus"
    out = run(cmd_go, q, "crypt")
    assert q.location == "paterdomus", ("death altar locked pre-quest", out)
    p.quests["priest_in_peril"] = "complete"
    p.location = "paterdomus"
    run(cmd_go, p, "crypt")
    assert p.location == "death_altar", "death altar open post-quest"
    p.add("rune essence", 5)
    run(cmd_craftrune, p, "")
    assert p.has("death rune"), "death runes craftable"
    # --- wilderness agility ---
    p.location = "deep_wilderness"
    run(cmd_go, p, "course")
    assert p.location == "wilderness_course", "wildy course reachable"
    xp0 = p.skills["agility"]
    run(cmd_agility, p, "")
    assert p.skills["agility"] - xp0 >= 48, "wildy lap grants big xp"
    q.location = "wilderness_course"
    q.skills["agility"] = XP_TABLE[10]
    out = run(cmd_agility, q, "")
    assert "level 52" in out, ("wildy course gated at 52", out)
    p.location = "agility_course"
    out = run(cmd_agility, p, "")
    assert "lap" in out.lower() or "slip" in out.lower(), ("barbarian course still runs", out)
    # --- slayer rewards ---
    p.location = "edgeville"
    p.slayer_points = 100
    out = run(cmd_slayerbuy, p, "")
    assert "slayer helmet" in out, ("rewards list shows", out)
    run(cmd_slayerbuy, p, "helmet")
    assert p.has("slayer helmet") and p.slayer_points == 40, "helmet bought"
    xp0 = p.skills["slayer"]
    run(cmd_slayerbuy, p, "tome")
    assert p.skills["slayer"] - xp0 == 2500 * XP_RATE, "tome grants xp"
    p.slayer_task = SlayerTask(monster="cow", amount=10, remaining=10)
    run(cmd_slayerbuy, p, "skip")
    assert p.slayer_task is None, "skip clears task"
    out = run(cmd_slayerbuy, p, "helmet")
    assert "need 60" in out, ("insufficient points refused", out)
    # helmet on-task bonus (max-hit comparison over identical seeds)
    run(p.equip_item, "slayer helmet", True)
    m = new_monster(Player(), "cow")
    on = max_hit_sample(SlayerTask(monster="cow", amount=10, remaining=10))
    off = max_hit_sample(None)
    assert on > off, ("helmet boosts on-task max hit", f"{on} vs {off}")
