"""Godswords: forged from three shards and a hilt; each has its own special attack."""

from __future__ import annotations

import random

from helpers import best_hit, champion, damage_shown, output

from onlyrunes.core.player import Player
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.specials import do_special
from onlyrunes.systems.skills.smithing import cmd_smith


def _forge(god):
    """A smith who makes the blade, fits the hilt and wields the sword."""
    p = champion(room="varrock_west_bank")
    p.add("godsword shard", 3)
    p.add(f"{god} hilt")
    out = output(cmd_smith, p, "godsword")
    assert p.has("godsword blade"), f"blade forged: {out}"
    output(cmd_smith, p, f"{god} godsword")
    assert p.has(f"{god} godsword"), f"{god} godsword assembled"
    output(p.equip_item, f"{god} godsword", True)
    p.spec_energy = 100
    return p


def _giant():
    return new_monster(Player(), "hill giant") | {"cur": 999, "hp": 999}


def test_bandos_shatters_defence():
    p, g = _forge("bandos"), _giant()
    def0 = g["defence"]
    random.seed(1)
    out = output(do_special, p, g)
    assert "SHATTERS" in out and g["defence"] == def0 - 15, f"bgs spec shatters defence: {out}"


def test_zamorak_freezes():
    p, foe = _forge("zamorak"), _giant()
    random.seed(2)
    out = output(do_special, p, foe)
    assert foe.get("stunned") is True, f"zgs freezes: {out}"
    buf = output(resolve_monster_hit, p, foe)
    assert "misses its turn" in buf, f"frozen foe misses its turn: {buf}"


def test_saradomin_heals():
    p, g3 = _forge("saradomin"), _giant()
    p.hp = 30
    p.prayer_points = 5
    random.seed(4)
    out = output(do_special, p, g3)
    assert p.hp > 30 and p.prayer_points > 5, f"sgs heals: {out}"


def test_forging_needs_the_level_the_hilt_and_an_anvil():
    q = champion()
    q.location = "varrock_west_bank"
    q.skills["smithing"] = XP_TABLE[79]
    q.add("godsword shard", 3)
    out = output(cmd_smith, q, "godsword")
    assert "level 80" in out and not q.has("godsword blade"), f"blade gated at 80 smithing: {out}"
    q.skills["smithing"] = XP_TABLE[80]
    output(cmd_smith, q, "godsword")
    assert q.has("godsword blade"), "blade at exactly 80"
    out = output(cmd_smith, q, "armadyl godsword")
    assert "armadyl hilt" in out and q.has("godsword blade"), (
        f"assembly needs the right hilt: {out}"
    )
    q.add("armadyl hilt")
    output(cmd_smith, q, "armadyl godsword")
    assert (
        q.has("armadyl godsword") and not q.has("godsword blade") and not q.has("armadyl hilt")
    ), "ags assembled, parts consumed"
    q.location = "lumbridge_forest"
    q.add("godsword shard", 3)
    out = output(cmd_smith, q, "godsword")
    assert "anvil" in out and q.count("godsword shard") == 3, f"no anvil, no forging: {out}"


def test_a_corpse_is_not_frozen():
    q = _forge("zamorak")
    weak = new_monster(Player(), "chicken")
    weak["cur"] = 1
    random.seed(3)
    out = output(do_special, q, weak)
    assert "frozen solid" not in out or weak["cur"] > 0, f"spec kill skips after-effect: {out}"


def test_armadyl_hits_hardest():
    q = _forge("armadyl")
    tgt = new_monster(Player(), "hill giant")
    tgt["hp"] = tgt["cur"] = 9999
    best_ags = 0
    random.seed(8)
    for _ in range(60):
        q.spec_energy = 100
        best_ags = max(best_ags, damage_shown(output(do_special, q, tgt)))
    normal_best = best_hit(q, tgt, 300)
    assert best_ags > normal_best, (
        f"AGS judgement out-hits normal swings: ags {best_ags} vs normal {normal_best}"
    )
