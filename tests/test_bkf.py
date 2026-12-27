"""Black Knights' Fortress: the 12-QP gate, the disguise gear-lock, the
cabbage sabotage, and multi-NPC talk. (Rewrite — the original suite was
lost to tmp cleanup.)"""

import contextlib
import io

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def test_bkf():
    p = Player("Squire")
    p.location = "white_knights_castle"
    # 12-QP gate
    out = do(p, "talk amik")
    assert quest_stage(p, "black_knights") == "not_started", ("amik demands 12 qp", out)
    for k in (
        "cooks_assistant",
        "sheep_shearer",
        "dorics_quest",
        "romeo_juliet",
        "vampyre_slayer",
        "ernest_chicken",
    ):
        p.quests[k] = "complete"
    assert quest_points(p) >= 12, "bots have 12 qp"
    out = do(p, "talk amik")
    assert quest_stage(p, "black_knights") == "infiltrate", ("quest starts with 12 qp", out)
    # multi-NPC room lists names
    out = do(p, "talk")
    assert "talk" in out.lower(), ("multi-npc room offers a pick", out)
    # the fortress demands the disguise
    p.location = "monastery"
    out = run(cmd_go, p, "fortress")
    assert p.location == "monastery" and "wearing" in out, ("fortress bars the undisguised", out)
    for it in ("bronze med helm", "iron chainbody"):
        p.add(it)
        run(p.equip_item, it, True)
    run(cmd_go, p, "fortress")
    assert p.location == "black_knights_fortress", "disguise admits you"
    # sabotage needs the cabbage
    if p.has("cabbage"):
        p.take("cabbage", p.count("cabbage"))
    out = run(cmd_search, p, "")
    assert quest_stage(p, "black_knights") == "infiltrate", ("no cabbage, no sabotage", out)
    p.add("cabbage")
    out = run(cmd_search, p, "")
    assert quest_stage(p, "black_knights") == "sabotaged", ("cabbage curdles the brew", out)
    # the reward
    p.location = "white_knights_castle"
    coins0 = p.count("coins")
    qp0 = quest_points(p)
    out = do(p, "talk amik")
    assert quest_stage(p, "black_knights") == "complete", ("quest complete", out)
    assert p.count("coins") - coins0 == 2500, "2,500 coins paid"
    assert quest_points(p) == qp0 + 3, "+3 quest points"
    # the fortress garrison
    assert "black knight" in MONSTERS, "black knight registered"
    blob = player_to_json(p)
    p2 = player_from_json(blob)
    assert p2.quests.get("black_knights") == "complete", "quest survives the save"
