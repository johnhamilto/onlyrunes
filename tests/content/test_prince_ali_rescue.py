"""Prince Ali Rescue: a wig and a key; afterwards the toll gate is free."""

from __future__ import annotations

from helpers import kitted, output

from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.core.player import Player
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.world.walking import cmd_go


def test_the_quest():
    p = kitted("al_kharid_palace", 40)
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "started", f"osman starts quest: {out}"
    out = output(cmd_talk, p, "")
    assert "balls of wool" in out, f"osman lists needs: {out}"
    p.add("ball of wool", 3)
    p.add("clay", 2)
    p.add("bronze bar")
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "rescue", f"stage rescue: {out}"
    assert p.has("blonde wig") and p.has("bronze key"), "got wig + key"
    assert not p.has("ball of wool") and not p.has("clay") and not p.has("bronze bar"), (
        "materials consumed"
    )

    # jail: search before/at the right place
    p.location = "draynor_village"
    out = output(cmd_go, p, "jail")
    assert p.location == "draynor_jail", f"jail reachable: {out}"
    out = output(cmd_search, p, "")
    assert quest_stage(p, "prince_ali") == "freed", f"prince freed: {out}"
    assert not p.has("blonde wig") and not p.has("bronze key"), "wig + key consumed"

    coins_before = p.count("coins")
    p.location = "al_kharid_palace"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "prince_ali") == "complete", f"prince ali complete: {out}"
    assert p.count("coins") - coins_before == 700, "700 coins"

    # toll gate now free
    p.location = "al_kharid_gate"
    c = p.count("coins")
    out = output(cmd_go, p, "east")
    assert p.location == "al_kharid_square" and p.count("coins") == c, (
        f"toll gate free after quest: {out}"
    )
    assert "wave you through" in out, f"free-passage message: {out}"


def test_the_toll_before_it():
    q = Player("Fresh")
    q.location = "al_kharid_gate"
    q.add("coins", 50)
    out = output(cmd_go, q, "east")
    assert q.count("coins") == 65, f"toll still charged pre-quest: {out}"
