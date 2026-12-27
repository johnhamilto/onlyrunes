"""Black Knights' Fortress: 12 quest points, a disguise, and a cabbage in the brew."""

from __future__ import annotations

from helpers import do, output, settle

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def test_the_quest():
    p = Player("Squire")
    p.location = "white_knights_castle"

    # 12-QP gate
    out = do(p, "talk amik")
    assert quest_stage(p, "black_knights") == "not_started", f"amik demands 12 qp: {out}"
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
    assert quest_stage(p, "black_knights") == "infiltrate", f"quest starts with 12 qp: {out}"

    # multi-NPC room lists names
    out = do(p, "talk")
    assert "talk" in out.lower(), f"multi-npc room offers a pick: {out}"

    # the fortress demands the disguise
    p.location = "monastery"
    out = output(cmd_go, p, "fortress")
    assert p.location == "monastery" and "wearing" in out, f"fortress bars the undisguised: {out}"
    for it in ("bronze med helm", "iron chainbody"):
        p.add(it)
        output(p.equip_item, it, True)
    output(cmd_go, p, "fortress")
    assert p.location == "black_knights_fortress", "disguise admits you"

    # sabotage needs the cabbage
    if p.has("cabbage"):
        p.take("cabbage", p.count("cabbage"))
    out = output(cmd_search, p, "")
    assert quest_stage(p, "black_knights") == "infiltrate", f"no cabbage, no sabotage: {out}"
    p.add("cabbage")
    out = output(cmd_search, p, "")
    assert quest_stage(p, "black_knights") == "sabotaged", f"cabbage curdles the brew: {out}"

    settle(p)
    # the reward
    p.location = "white_knights_castle"
    coins0 = p.count("coins")
    qp0 = quest_points(p)
    out = do(p, "talk amik")
    assert quest_stage(p, "black_knights") == "complete", f"quest complete: {out}"
    assert p.count("coins") - coins0 == 2500, "2,500 coins paid"
    assert quest_points(p) == qp0 + 3, "+3 quest points"

    # the fortress garrison
    assert "black knight" in MONSTERS, "black knight registered"
    blob = player_to_json(p)
    p2 = player_from_json(blob)
    assert p2.quests.get("black_knights") == "complete", "quest survives the save"
