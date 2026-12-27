"""Hunter: traps in the Feldip hills, checked some time later."""

from __future__ import annotations

from helpers import do, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.economy.shops import cmd_buy
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.hunter import _trap_slots, cmd_checktraps, cmd_settrap
from onlyrunes.systems.world.walking import cmd_go


def _trapper():
    p = Player("Tester")
    p.members, p.location = True, "feldip_hills"
    return p


def test_the_skill_exists():
    assert "hunter" in SKILLS and len(SKILLS) == 23, "hunter registered"
    assert "hunter cape" in ITEMS, "hunter cape"


def test_setting_the_first_trap():
    p = _trapper()
    p.location = "ardougne"
    output(cmd_go, p, "south")
    assert p.location == "feldip_hills", "feldip reachable"
    out = output(cmd_settrap, p, "")
    assert "crimson swift" in out, f"settrap lists creatures: {out}"
    out = output(cmd_settrap, p, "chinchompa")
    assert "level 53" in out, f"level gate: {out}"
    p.add("coins", 100)
    output(cmd_buy, p, "bird snare")
    output(cmd_settrap, p, "swift")
    assert len(p.traps) == 1, "trap set"
    p.add("bird snare")
    out = output(cmd_settrap, p, "swift")
    assert "only manage 1" in out, f"slot cap at lvl 1: {out}"
    out = output(cmd_checktraps, p, "")
    assert "hasn't sprung" in out, f"not sprung yet: {out}"


def _set_trap_and_wait(p):
    if not p.has("bird snare"):
        p.add("bird snare")
    output(cmd_settrap, p, "swift")
    for _ in range(13):
        do(p, "look")


def test_a_catch():
    p, out = _trapper(), ""
    for _ in range(20):
        if not p.traps:
            _set_trap_and_wait(p)
        out += output(cmd_checktraps, p, "")
        if "Caught a crimson swift" in out:
            break
    assert "Caught a crimson swift" in out, "caught a swift eventually"
    assert p.has("raw bird meat") and p.has("feather"), "loot granted"
    assert p.skills["hunter"] > 0, "hunter xp"
    p.add("tinderbox")
    p.add("logs")
    do(p, "light logs")
    out = output(cmd_cook, p, "raw bird meat")
    assert "cook" in out.lower(), f"bird meat cookable: {out}"


def test_traps_stay_where_they_are_and_are_saved():
    p = _trapper()
    p.add("bird snare")
    output(cmd_settrap, p, "swift")
    p.location = "lumbridge_castle"
    out = output(cmd_checktraps, p, "")
    assert "Feldip" in out, f"remote check points home: {out}"
    p.skills["hunter"] = XP_TABLE[80]
    assert _trap_slots(p) == 5, "5 slots at 80"
    p2 = deserialize(serialize(p))
    assert p2.traps == p.traps, "traps serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "traps"})
    assert old.traps == {}, "old saves default no traps"


def test_it_is_for_members():
    q = Player("F")
    q.location = "feldip_hills"
    out = output(cmd_settrap, q, "swift")
    assert "members skill" in out, f"hunter members-gated: {out}"
