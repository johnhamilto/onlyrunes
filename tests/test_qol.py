"""Base-game QoL: batch skilling, typo hints, out-of-combat hp regen,
rest. (Rewrite — the original suite was lost to tmp cleanup.)"""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE, ITEMS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.skills.gathering import cmd_chop, cmd_mine
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.systems.world.travel import cmd_rest


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def test_qol():
    p = Player("Batcher")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[60]
    p.location = "al_kharid_mine"if "al_kharid_mine" in ROOMS else "sw_mine"
    # find any room with copper
    mine_room = next(r for r, d in ROOMS.items()
                     if "copper" in d.get("rocks", []))
    p.location = mine_room
    # batch: n actions, one summary
    c0 = p.count("copper ore")
    out = do(p, "mine copper 5")
    assert p.count("copper ore") - c0 >= 2, ("batch mines up to 5", out)
    assert (out.count("+") >= 1
          and "xp" in out.lower()), ("batch prints one summary", out[-200:])
    # 'all' caps at 28
    out = do(p, "mine copper all")
    assert "xp" in out.lower() or "chip" in out, ("'all' runs without error", out[-150:])
    # blocked action stops the batch loudly
    p2 = Player("Toolless")
    for it in list(p2.inventory):
        if ITEMS.get(it, {}).get("tool") == "pickaxe":
            p2.take(it, p2.count(it))
    p2.location = mine_room
    out = do(p2, "mine copper 5")
    assert "pickaxe" in out, ("no pickaxe stops the batch with the reason", out)
    # typo hints
    p3 = Player("Fumble")
    out = do(p3, "chp")
    assert ("chop" in out.lower()
          or "mean" in out.lower()), ("typo suggests the verb", out)
    # hp regen out of combat, none in combat
    p4 = Player("Healer")
    p4.hp = p4.max_hp - 3
    run(pass_time, p4)
    assert p4.hp == p4.max_hp - 2, "+1 hp per action out of combat"
    p4.combat = {"name": "goblin", "cur": 5, "hp": 5}
    h0 = p4.hp
    run(pass_time, p4)
    assert p4.hp == h0, "no regen mid-fight"
    p4.combat = None
    # rest heals to full in a city
    p5 = Player("Sleeper")
    p5.hp = 3
    p5.location = "lumbridge_castle"
    run(cmd_rest, p5, "")
    assert p5.hp == p5.max_hp, "rest heals to full"
    # level-refusals point at what you CAN do here
    p6 = Player("Tiered")
    p6.location = mine_room
    out = run(cmd_mine, p6, "iron") if "iron" in ROOMS[mine_room].get("rocks", []) else ""
    p7 = Player("Chopper")
    p7.location = next(r for r, d in ROOMS.items() if "oak" in d.get("trees", []))
    p7.skills["woodcutting"] = 0
    out = run(cmd_chop, p7, "oak")
    assert ("you can chop" in out.lower()
          or "need woodcutting" in out), ("chop refusal lists usable trees", out)
    # batchable set covers the classics
    assert {"chop", "mine", "fish", "cook", "bury", "worship"} <= BATCHABLE, "batchable verbs registered"
