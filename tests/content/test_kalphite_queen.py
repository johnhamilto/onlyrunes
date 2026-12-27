"""The Kalphite Queen: a carapace that blunts all but crush, then a second form."""

from __future__ import annotations

import random

from helpers import best_hit, champion, do

from onlyrunes.core.player import Player
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.records.goals import next_goal
from onlyrunes.systems.saves import deserialize, serialize


def _hunter():
    p = champion(food="swordfish")
    p.add("waterskin", 80)
    return p


def test_the_carapace_weakens_slashes():
    kq = new_monster(Player(), "kalphite queen")
    assert kq.get("carapace") and kq.get("transform"), "kq flagged two-phase"
    p, best = _hunter(), {}
    for style in ("slash", "crush"):
        do(p, f"style {style}")
        random.seed(9)
        best[style] = best_hit(p, kq)
    assert best["slash"] <= best["crush"] * 0.75, f"carapace punishes non-crush: {best}"


def test_both_phases():
    k = _hunter()
    k.location = "kq_lair"
    random.seed(31)
    do(k, "style crush")
    do(k, "fight kalphite queen")
    saw_transform = False
    guard = 0
    while k.combat is not None and k.hp > 0 and guard < 900:
        guard += 1
        if k.prayer_points < 15:
            k.prayer_points = k.prayer_max()
        out = do(k, "eat swordfish") if k.hp < 55 and k.has("swordfish") else do(k, "attack")
        saw_transform = saw_transform or "takes wing" in out
    assert k.combat is None and k.hp > 0, f"queen slain: hp={k.hp} n={guard}"
    assert saw_transform, "both phases fought"
    assert "kalphite queen" in k.bosses, "kq in boss log"
    assert "hive_slayer" in earned_achievements(k), "hive slayer achievement"
    p2 = deserialize(serialize(k))
    assert p2.hp == k.hp, "desert saves clean"


def test_a_goal_can_be_shown_near_the_end():
    assert next_goal(_hunter()), "goal can point at the queen"
