"""Creature of Fenkenstrain: parts for the doctor, then the creature gets loose."""

from __future__ import annotations

from helpers import champion, do, fight, kitted, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.web.api import player_from_json, player_to_json


def test_the_quest():
    pf = champion()
    pf.quests.pop("fenkenstrain", None)
    pf.location = "fenkenstrain_castle"
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "parts", f"doctor starts the quest: {out}"
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "parts", f"refused without materials: {out}"
    pf.add("big bones", 5)
    pf.add("needle")
    pf.add("thread")
    out = do(pf, "talk")
    assert quest_stage(pf, "fenkenstrain") == "creature" and "the experiment" in room_monsters(
        pf, "fenkenstrain_castle"
    ), f"creature stitched and loose: {out}"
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
    ), f"quest complete +1 QP: {out}"


def test_experiments_are_good_training():
    m = MONSTERS["experiment"]
    assert m["hp"] == 100 and m["max_hit"] == 3, "experiments are xp pinatas"


def test_it_is_saved_and_in_the_journal():
    pz = kitted()
    pz.quests["fenkenstrain"] = "parts"
    pz.add("black mask")
    blob = player_to_json(pz)
    pz2 = player_from_json(blob)
    assert pz2.quests.get("fenkenstrain") == "parts" and pz2.has("black mask"), (
        "stage + mask survive"
    )
    j = Player("J")
    out = output(cmd_quests, j, "")
    assert "Creature of Fenkenstrain" in out and "start: Dr Fenkenstrain" in out, (
        "journal lists fenkenstrain"
    )
