"""Cooking on a campfire, while it burns."""

from __future__ import annotations

from helpers import do, kitted, output

from onlyrunes.systems.skills.cooking import _has_fire, cmd_cook


def test_a_fire_cooks_until_it_burns_out():
    p = kitted("lumbridge_forest", 80, raw_trout=2)
    out = output(cmd_cook, p, "raw trout")
    assert "fire" in out and p.has("raw trout"), f"cooking blocked without fire: {out}"
    p.add("tinderbox")
    p.add("logs", 2)
    out = do(p, "light logs")
    assert _has_fire(p), f"fire lit: {out}"
    out = output(cmd_cook, p, "raw trout")
    assert p.count("raw trout") <= 1, f"cooked on campfire: {out}"
    p.fire["left"] = 1
    do(p, "look")  # tick burns it out
    assert not _has_fire(p), "fire burns out"
    out = output(cmd_cook, p, "raw trout")
    assert p.has("raw trout"), f"no cooking after burnout: {out}"
