"""Two-handed weapons: no shield alongside godswords, bows, spears, mauls."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import session
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.beta import cmd_devmax
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.records.examine import cmd_examine


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return " ".join(buf.getvalue().split())  # wrap-tolerant


def test_twohand():
    for n in (
        "bandos godsword",
        "magic shortbow",
        "granite maul",
        "zamorakian spear",
        "hill giant club",
        "karil's crossbow",
        "dharok's greataxe",
        "saradomin sword",
        "yew longbow",
        "guthan's warspear",
        "torag's hammers",
        "verac's flail",
    ):
        assert ITEMS[n]["equip"].get("two_handed") is True, f"2h flag: {n}"
    for n in (
        "abyssal whip",
        "rune scimitar",
        "rune crossbow",
        "ahrim's staff",
        "dragon dagger",
        "bronze sword",
        "saradomin godsword",
    ):
        expected = n == "saradomin godsword"
        assert bool(ITEMS[n]["equip"].get("two_handed")) is expected, (
            f"{'2h' if expected else '1h'}: {n}"
        )
    p = Player("Tester")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.add("rune kiteshield")
    p.add("bandos godsword")
    run(p.equip_item, "rune kiteshield", True)
    out = run(p.equip_item, "bandos godsword")
    assert p.equipment["shield"] is None and p.equipment["weapon"] == "bandos godsword", (
        "2h evicts shield",
        out,
    )
    assert p.has("rune kiteshield"), "shield back in pack"
    assert "needs both hands" in out, ("message explains", out)
    out = run(p.equip_item, "rune kiteshield")
    assert p.equipment["weapon"] is None and p.equipment["shield"] == "rune kiteshield", (
        "shield evicts 2h weapon",
        out,
    )
    assert p.has("bandos godsword"), "weapon back in pack"
    p.add("abyssal whip")
    run(p.equip_item, "abyssal whip", True)
    assert p.equipment["weapon"] == "abyssal whip" and p.equipment["shield"] == "rune kiteshield", (
        "1h + shield coexist"
    )
    melee = best_gear_for_style("melee")
    assert ITEMS[melee.get("weapon", "")]["equip"].get("two_handed") and "shield" not in melee, (
        "melee BIS: 2h weapon, no shield",
        melee.get("weapon"),
    )
    ranged = best_gear_for_style("ranged")
    w = ranged.get("weapon", "")
    is2h = ITEMS[w]["equip"].get("two_handed", False)
    assert ("shield" not in ranged) == bool(is2h), "ranged BIS respects 2h"
    q = Player("Max")
    session.beta = True
    run(cmd_devmax, q, "")
    w = q.equipment.get("weapon")
    if ITEMS.get(w, {}).get("equip", {}).get("two_handed"):
        assert q.equipment.get("shield") is None, "maxme: no shield with 2h"
    else:
        assert True, "maxme: no shield with 2h"
    r = Player("R")
    r.members = True
    for s in SKILLS:
        r.skills[s] = XP_TABLE[80]
    r.style = "ranged"
    r.add("magic shortbow")
    r.add("rune arrow", 100)
    run(r.equip_item, "magic shortbow", True)
    run(r.equip_item, "rune arrow", True)
    m = new_monster(Player(), "cow")
    out = run(resolve_player_hit, r, m)
    assert "shoot" in out or "glances" in out or "fail" in out, ("2h bow shoots fine", out)
    out = run(cmd_examine, p, "bandos godsword")
    assert "two-handed" in out, ("examine says two-handed", out)
