"""The Giant Mole: dig in Falador Park, and hit it before it burrows away."""

from __future__ import annotations

from helpers import champion, do, output

from onlyrunes.content.morytania.barrows import cmd_dig
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.world.walking import cmd_go


def test_the_mole():
    p = champion(room="falador_square", food="swordfish")
    output(cmd_go, p, "park")
    out = output(cmd_dig, p, "")
    assert "spade" in out and p.location == "falador_park", f"dig needs spade at park: {out}"
    p.add("spade")
    out = output(cmd_dig, p, "")
    assert p.location == "mole_lair", f"dig enters mole lair: {out}"
    do(p, "fight giant mole")
    n = 0
    saw_burrow = False
    while p.combat is not None and p.hp > 0 and n < 600:
        out = do(p, "attack" if p.hp > 40 or not p.has("swordfish") else "eat swordfish")
        saw_burrow = saw_burrow or "burrows away" in out
        n += 1
    assert p.combat is None and p.hp > 0, f"giant mole slain: hp={p.hp} n={n}"
    assert saw_burrow, "mole burrow-heal seen"
    assert p.has("mole claw") and p.has("mole skin"), "mole drops"
    assert "whack_a_mole" in earned_achievements(p), "whack-a-mole achievement"
