"""Enter alone repeats the last command."""

from __future__ import annotations

from helpers import do, kitted

from onlyrunes.core.player import Player


def test_enter_repeats_the_last_command_that_worked():
    p = Player("Repeater")
    do(p, "stats")
    out = do(p, "")
    assert "(again: stats)" in out, f"Enter repeats the last command: {out[:200]}"
    assert "attack" in out.lower(), f"repeat actually ran it: {out[:300]}"
    p2 = Player("Silent")
    out = do(p2, "")
    assert out.strip() == "", f"Enter with no history does nothing: {out[:120]}"
    out = do(p, "zzzznonsense")
    out = do(p, "")
    assert "(again: stats)" in out, f"typos are not remembered for repeat: {out[:200]}"


def test_enter_after_a_kill_fights_again():
    p3 = kitted("cow_field", 60)
    out = do(p3, "fight cow")
    guard = 0
    while p3.combat is not None and guard < 60:
        do(p3, "attack")
        guard += 1
    assert p3.combat is None, "fight ended"
    out = do(p3, "")
    assert "(again: fight cow)" in out and p3.combat is not None, (
        f"Enter after a kill re-fights: {out[:200]}"
    )
