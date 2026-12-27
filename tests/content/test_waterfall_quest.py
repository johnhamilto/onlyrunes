"""Waterfall Quest: Glarial's amulet opens the cave behind the falls."""

from __future__ import annotations

from helpers import champion, do, output, settle

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.systems.quests.journal import quest_points, quest_stage
from onlyrunes.systems.world.walking import cmd_go


def test_the_quest():
    p4 = champion()
    p4.location = "baxtorian_falls"
    out = output(cmd_go, p4, "cave")
    assert p4.location == "baxtorian_falls" and "Waterfall" in out, f"cave sealed pre-amulet: {out}"
    out = do(p4, "talk")
    assert quest_stage(p4, "waterfall_quest") == "started", f"almera starts the quest: {out}"
    out = output(cmd_search, p4, "")
    assert p4.has("glarial's amulet") and quest_stage(p4, "waterfall_quest") == "amulet", (
        f"tombstone yields the amulet: {out}"
    )
    atk0, str0 = p4.skills["attack"], p4.skills["strength"]
    qp0 = quest_points(p4)
    output(cmd_go, p4, "cave")
    settle(p4)
    assert p4.location == "waterfall_cave", "cave opens with the amulet"
    out = output(cmd_search, p4, "")
    assert quest_stage(p4, "waterfall_quest") == "complete", f"chalice completes the quest: {out}"
    assert quest_points(p4) == qp0 + 1, "+1 QP"
    assert p4.skills["attack"] - atk0 >= 27500 and p4.skills["strength"] - str0 >= 27500, (
        f"13,750 attack AND strength xp: atk +{p4.skills['attack'] - atk0}"
    )
