"""Firemaking: harder logs need a higher level."""

from __future__ import annotations

from helpers import attempt, player


def test_magic_logs_need_level_75(in_browser):
    p = player("varrock_square", 74, magic_logs=1, tinderbox=1)
    assert attempt(p, "light magic logs")[1], "magic logs need 75"
