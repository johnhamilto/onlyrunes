"""Priest in Peril: the temple guardian, and the way into Morytania."""

from __future__ import annotations

import random

from helpers import champion, do, output

from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.world.walking import cmd_go


def test_the_quest():
    p = champion(room="varrock_palace")
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "started", f"roald starts quest: {out}"
    p.location = "varrock_east_bank"
    out = output(cmd_go, p, "east")
    assert p.location == "paterdomus", f"paterdomus reachable: {out}"
    out = output(cmd_go, p, "cross")
    assert p.location == "paterdomus", f"canifis locked pre-quest: {out}"
    assert "Priest in Peril" in out, f"lock names the quest: {out}"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "guardian" and "temple guardian" in room_monsters(
        p, "paterdomus"
    ), f"drezel spawns guardian: {out}"

    random.seed(9)
    prayer0 = p.skills["prayer"]
    do(p, "fight temple guardian")
    n = 0
    while p.combat is not None and p.hp > 0 and n < 200:
        do(p, "attack")
        n += 1
    assert quest_stage(p, "priest_in_peril") == "cleansed", "guardian slain -> cleansed"
    assert "temple guardian" not in room_monsters(p, "paterdomus"), "guardian removed from room"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "priest_in_peril") == "complete", f"quest complete: {out}"
    assert p.skills["prayer"] - prayer0 >= 1406 * 2, "1406 prayer xp"

    out = output(cmd_go, p, "cross")
    assert p.location == "canifis", f"canifis open post-quest: {out}"
