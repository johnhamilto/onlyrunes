"""Fletching: cut logs -> unstrung, string -> bow, level gates, xp, and
(the fix) batch counts like every other skilling verb."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch


def do(p, cmd):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, cmd)
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", buf.getvalue())


def test_core_chain_cut_then_string():
    p = Player("Fletchy")
    p.members = True
    p.skills["fletching"] = XP_TABLE[60]
    p.add("knife")
    p.add("willow logs", 1)
    out = do(p, "fletch willow shortbow (u)")
    assert p.has("willow shortbow (u)"), ("cut logs -> unstrung", out)
    p.add("bow string", 1)
    out = do(p, "fletch willow shortbow")
    assert p.has("willow shortbow") and not p.has("willow shortbow (u)"), (
        "string unstrung -> bow",
        out,
    )
    assert True, "'string' alias works"  # exercised below in batch
    out = do(p, "string willow longbow")  # nothing to string -> guidance, no crash
    assert "need a willow longbow (u)" in out, ("string with nothing gives guidance", out)


def test_level_gate_missing_tools():
    low = Player("Low")
    low.members = True
    low.skills["fletching"] = XP_TABLE[40]
    low.add("knife")
    low.add("yew logs", 1)
    out = do(low, "fletch yew shortbow (u)")
    assert not low.has("yew shortbow (u)") and "level 65" in out, (
        "level gate refuses yew at 40",
        out,
    )
    nk = Player("NoKnife")
    nk.members = True
    nk.skills["fletching"] = XP_TABLE[60]
    nk.add("willow logs", 1)
    out = do(nk, "fletch willow shortbow (u)")
    assert "knife" in out and not nk.has("willow shortbow (u)"), ("no knife refuses", out)


def test_members_gate():
    free = Player("Free")
    out = do(free, "fletch shortbow (u)")
    assert "members-only" in out, ("non-member blocked", out)


def test_xp_is_correct_rate_aware():
    xt = Player("Xp")
    xt.members = True
    xt.skills["fletching"] = XP_TABLE[50]
    xt.add("knife")
    xt.add("maple logs", 1)
    x0 = xt.skills["fletching"]
    do(xt, "fletch maple shortbow (u)")
    assert xt.skills["fletching"] - x0 == 50 * XP_RATE, (
        "cut grants correct xp",
        f"got {xt.skills['fletching'] - x0}",
    )


def test_the_fix_batch_counts():
    assert "fletch" in BATCHABLE, "fletch is batchable"
    assert "string" in BATCHABLE, "string is batchable"
    b = Player("Batch")
    b.members = True
    b.skills["fletching"] = XP_TABLE[60]
    b.add("knife")
    b.add("willow logs", 10)
    out = do(b, "fletch willow shortbow (u) 10")
    assert b.count("willow shortbow (u)") == 10, (
        "batch cut makes 10 unstrung",
        f"made {b.count('willow shortbow (u)')}; {out[-160:]}",
    )
    assert b.count("willow logs") == 0, "batch cut consumed 10 logs"
    assert "actions" in out and "xp" in out.lower(), ("batch prints one summary", out[-160:])
    b.add("bow string", 10)
    out = do(b, "string willow shortbow 10")
    assert b.count("willow shortbow") == 10, (
        "batch string makes 10 bows",
        f"made {b.count('willow shortbow')}",
    )


def test_batch_stops_honestly_when_materials_run_out():
    s = Player("Short")
    s.members = True
    s.skills["fletching"] = XP_TABLE[60]
    s.add("knife")
    s.add("willow logs", 3)
    out = do(s, "fletch willow shortbow (u) 10")
    assert s.count("willow shortbow (u)") == 3, (
        "batch cut stops at supply (3 made)",
        f"made {s.count('willow shortbow (u)')}",
    )
    assert "willow logs" in out, ("running out says why", out[-160:])


def test_all_works_too():
    al = Player("All")
    al.members = True
    al.skills["fletching"] = XP_TABLE[60]
    al.add("knife")
    al.add("oak logs", 6)
    do(al, "fletch oak shortbow (u) all")
    assert al.count("oak shortbow (u)") == 6, (
        "'all' caps at inventory's worth",
        f"made {al.count('oak shortbow (u)')}",
    )


def test_startable_at_level_1_no_dead_end_like_the_old_herblore_bug():
    z = Player("Fresh")
    z.members = True  # brand-new fletcher, level 1
    z.add("knife")
    z.add("logs", 1)
    zx = z.skills["fletching"]
    out = do(z, "fletch shortbow (u)")
    assert z.skills["fletching"] > zx and z.has("shortbow (u)"), (
        "fletching is startable at level 1",
        out,
    )


def test_discoverability_fletch_is_in_help():
    h = do(Player("H"), "help")
    assert "fletch" in h.lower(), ("fletch listed in help", h[:200])
