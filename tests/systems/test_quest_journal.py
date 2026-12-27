"""The quest journal: hints for each stage, and enough quest points to go on."""

from __future__ import annotations

from helpers import output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ALL_QUESTS, QUEST_POINTS
from onlyrunes.systems.quests.journal import cmd_quests
from onlyrunes.systems.saves import deserialize, serialize


def test_hints_for_the_stage_you_are_at():
    q = Player("Fresh")
    q.quests["dragon_slayer"] = "maps"
    q.quests["knights_sword"] = "forge"
    out = output(cmd_quests, q, "")
    assert "Melzar's Maze" in out, f"hint for dragon slayer stage: {out}"
    assert "blurite" in out, f"hint for knight's sword stage: {out}"
    assert "Prince Ali Rescue" in out, "new quests in journal"
    assert out.rindex("Dragon Slayer") > out.rindex("Prince Ali Rescue"), (
        "dragon slayer listed last"
    )


def test_enough_points_before_dragon_slayer():
    total = sum(QUEST_POINTS[k] for k in ALL_QUESTS if k != "dragon_slayer")
    assert total >= 27, f"pre-DS quest points >= 27 (12-QP gate stays reachable): {total}"


def test_a_stage_is_saved():
    p = Player("Tester")
    p.quests["knights_sword"] = "forge"
    p2 = deserialize(serialize(p))
    assert p2.quests["knights_sword"] == "forge", "round-trip keeps stage"
