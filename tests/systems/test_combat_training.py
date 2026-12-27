"""'train' chooses which melee skill a fight teaches."""

from __future__ import annotations

from helpers import do, kitted, output

from onlyrunes.systems.character.outfits import cmd_train
from onlyrunes.systems.combat.victory import _award_combat_xp
from onlyrunes.systems.saves import deserialize, serialize


def test_the_focus():
    p = kitted(level=50)
    out = do(p, "train strength")
    assert p.train == "strength", f"train sets focus: {out}"
    xp0 = {s: p.skills[s] for s in ("attack", "strength", "defence")}
    output(_award_combat_xp, p, 30)
    assert (
        p.skills["strength"] > xp0["strength"]
        and p.skills["attack"] == xp0["attack"]
        and p.skills["defence"] == xp0["defence"]
    ), "focused xp goes to strength"
    do(p, "train shared")
    xp0 = {s: p.skills[s] for s in ("attack", "strength", "defence")}
    output(_award_combat_xp, p, 30)
    assert all(p.skills[s] > xp0[s] for s in xp0), "shared splits three ways"
    out = output(cmd_train, p, "sideways")
    assert "Train what?" in out, f"bad focus explained: {out}"
    out = output(cmd_train, p, "")
    assert "shared" in out, f"bare train shows current: {out}"
    p2 = deserialize(serialize(p))
    assert p2.train == "shared", "focus serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "train"})
    assert old.train == "shared", "old saves default shared"
