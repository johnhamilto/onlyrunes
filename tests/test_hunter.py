"""Hunter — the 23rd skill: traps on the action clock at Feldip."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.economy.shops import cmd_buy
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.hunter import _trap_slots, cmd_checktraps, cmd_settrap
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_hunter():
    assert "hunter" in SKILLS and len(SKILLS) == 23, "hunter registered"
    assert "hunter cape" in ITEMS, "hunter cape"
    p = Player("Tester")
    p.members = True
    p.location = "ardougne"
    run(cmd_go, p, "south")
    assert p.location == "feldip_hills", "feldip reachable"
    out = run(cmd_settrap, p, "")
    assert "crimson swift" in out, ("settrap lists creatures", out)
    out = run(cmd_settrap, p, "chinchompa")
    assert "level 53" in out, ("level gate", out)
    p.add("coins", 100)
    run(cmd_buy, p, "bird snare")
    run(cmd_settrap, p, "swift")
    assert len(p.traps) == 1, "trap set"
    p.add("bird snare")
    out = run(cmd_settrap, p, "swift")
    assert "only manage 1" in out, ("slot cap at lvl 1", out)
    out = run(cmd_checktraps, p, "")
    assert "hasn't sprung" in out, ("not sprung yet", out)
    for _ in range(13):
        run(dispatch, p, "look")
    caught = False
    for _ in range(20):
        out = run(cmd_checktraps, p, "")
        if "Caught a crimson swift" in out:
            caught = True
            break
        if not p.traps:
            if not p.has("bird snare"):
                p.add("bird snare")
            run(cmd_settrap, p, "swift")
            for _ in range(13):
                run(dispatch, p, "look")
    assert caught, "caught a swift eventually"
    assert p.has("raw bird meat") and p.has("feather"), "loot granted"
    assert p.skills["hunter"] > 0, "hunter xp"
    p.add("tinderbox")
    p.add("logs")
    p.add("tinderbox")
    p.add("logs")
    run(dispatch, p, "light logs")
    out = run(cmd_cook, p, "raw bird meat")
    assert "cook" in out.lower(), ("bird meat cookable", out)
    p.add("bird snare")
    run(cmd_settrap, p, "swift")
    p.location = "lumbridge_castle"
    out = run(cmd_checktraps, p, "")
    assert "Feldip" in out, ("remote check points home", out)
    p.skills["hunter"] = XP_TABLE[80]
    assert _trap_slots(p) == 5, "5 slots at 80"
    p2 = deserialize(serialize(p))
    assert p2.traps == p.traps, "traps serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "traps"})
    assert old.traps == {}, "old saves default no traps"
    q = Player("F")
    q.location = "feldip_hills"
    out = run(cmd_settrap, q, "swift")
    assert "members skill" in out, ("hunter members-gated", out)
