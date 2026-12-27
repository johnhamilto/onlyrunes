"""Fletching: cutting logs, stringing bows, and making many at once."""

from __future__ import annotations

from helpers import do, kitted, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import BATCHABLE
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.specials import SPECIAL_ATTACKS
from onlyrunes.systems.skills.fletching import cmd_fletch


def _fletcher(level=60, **items):
    p = kitted("lumbridge_castle", level, **items)
    p.add("knife")
    return p


def test_cutting_then_stringing():
    p = _fletcher(willow_logs=1)
    out = do(p, "fletch willow shortbow (u)")
    assert p.has("willow shortbow (u)"), f"cut logs -> unstrung: {out}"
    p.add("bow string", 1)
    out = do(p, "fletch willow shortbow")
    assert p.has("willow shortbow") and not p.has("willow shortbow (u)"), (
        f"string unstrung -> bow: {out}"
    )
    out = do(p, "string willow longbow")  # nothing to string -> guidance, no crash
    assert "need a willow longbow (u)" in out, f"string with nothing gives guidance: {out}"


def test_string_is_another_word_for_it():
    p = _fletcher(bow_string=1)
    p.add("willow longbow (u)")
    do(p, "string willow longbow")
    assert p.has("willow longbow"), "'string' alias works"


def test_what_stops_a_fletcher():
    low = _fletcher(40, yew_logs=1)
    out = do(low, "fletch yew shortbow (u)")
    assert not low.has("yew shortbow (u)") and "level 65" in out, (
        f"level gate refuses yew at 40: {out}"
    )
    nk = Player("NoKnife")
    nk.members = True
    nk.skills["fletching"] = XP_TABLE[60]
    nk.add("willow logs", 1)
    out = do(nk, "fletch willow shortbow (u)")
    assert "knife" in out and not nk.has("willow shortbow (u)"), f"no knife refuses: {out}"

    # members gate
    free = Player("Free")
    out = do(free, "fletch shortbow (u)")
    assert "members-only" in out, f"non-member blocked: {out}"


def test_xp():
    xt = _fletcher(50, maple_logs=1)
    x0 = xt.skills["fletching"]
    do(xt, "fletch maple shortbow (u)")
    assert xt.skills["fletching"] - x0 == 50 * XP_RATE, (
        f"cut grants correct xp: got {xt.skills['fletching'] - x0}"
    )


def test_many_at_once():
    assert "fletch" in BATCHABLE, "fletch is batchable"
    assert "string" in BATCHABLE, "string is batchable"
    b = _fletcher(willow_logs=10)
    out = do(b, "fletch willow shortbow (u) 10")
    assert b.count("willow shortbow (u)") == 10, (
        f"batch cut makes 10 unstrung: made {b.count('willow shortbow (u)')}; {out[-160:]}"
    )
    assert b.count("willow logs") == 0, "batch cut consumed 10 logs"
    assert "actions" in out and "xp" in out.lower(), f"batch prints one summary: {out[-160:]}"

    b.add("bow string", 10)
    out = do(b, "string willow shortbow 10")
    assert b.count("willow shortbow") == 10, (
        f"batch string makes 10 bows: made {b.count('willow shortbow')}"
    )


def test_a_batch_stops_with_the_materials():
    s = _fletcher(willow_logs=3)
    out = do(s, "fletch willow shortbow (u) 10")
    assert s.count("willow shortbow (u)") == 3, (
        f"batch cut stops at supply (3 made): made {s.count('willow shortbow (u)')}"
    )
    assert "willow logs" in out, f"running out says why: {out[-160:]}"


def test_all_uses_what_you_carry():
    al = _fletcher(oak_logs=6)
    do(al, "fletch oak shortbow (u) all")
    assert al.count("oak shortbow (u)") == 6, (
        f"'all' caps at inventory's worth: made {al.count('oak shortbow (u)')}"
    )


def test_a_beginner_can_start():
    z = Player("Fresh")
    z.members = True  # brand-new fletcher, level 1
    z.add("knife")
    z.add("logs", 1)
    zx = z.skills["fletching"]
    out = do(z, "fletch shortbow (u)")
    assert z.skills["fletching"] > zx and z.has("shortbow (u)"), (
        f"fletching is startable at level 1: {out}"
    )


def test_help_mentions_it():
    h = do(Player("H"), "help")
    assert "fletch" in h.lower(), f"fletch listed in help: {h[:200]}"


def test_a_magic_shortbow():
    p = _fletcher(80, magic_logs=1)
    out = output(cmd_fletch, p, "magic shortbow (u)")
    assert p.has("magic shortbow (u)"), f"magic shortbow fletched (u): {out}"
    p.add("bow string")
    out = output(cmd_fletch, p, "magic shortbow")
    assert p.has("magic shortbow"), f"magic shortbow strung: {out}"
    assert "magic shortbow" in SPECIAL_ATTACKS, "fletched bow has the spec"
