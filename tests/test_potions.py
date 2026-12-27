"""Higher potions: what each one does, limits, and what auto-fights drink."""

import contextlib
import io
import json

import pytest

from onlyrunes.core.player import Player
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.character.consumables import (
    POTION_KILLS,
    foods_carried,
    potion_on,
    potions_wear_off,
)
from onlyrunes.systems.combat.auto_care import auto_boost, auto_sip
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.status import tick_poison
from onlyrunes.systems.house.comforts import meals_ready
from onlyrunes.systems.records.guide import _item_guide
from onlyrunes.systems.skills.potions import HIGH_POTIONS, brew_needs
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(level=99, room="lumbridge_castle", **items):
    p = Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return strip_ansi(o["text"]), o


def quiet(f, *args):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        r = f(*args)
    return r, strip_ansi(b.getvalue())


def test_brews_32_over_the_top_but_not_without_limit_no_drain():
    p = player(saradomin_brew=9)
    p.hp = 20
    run(p, "eat")
    assert 52 <= p.hp <= 53 and p.count("saradomin brew") == 8, ("a brew heals 32 as food", p.hp)
    run(p, "drink saradomin brew")
    run(p, "drink saradomin brew")
    run(p, "drink saradomin brew")
    run(p, "drink saradomin brew")
    assert p.hp == 99 + 16, ("over the maximum, then stops", p.hp)
    n = p.count("saradomin brew")
    assert (
        run(p, "drink saradomin brew")[1]["failed"]
        and run(p, "eat")[1]["failed"]
        and p.count("saradomin brew") == n
    ), "full: kept"
    assert p.lvl("defence") == 99 + 21 and all(
        p.lvl(s) == 99 for s in ("attack", "strength", "ranged", "magic")
    ), "defence up, nothing down"
    assert foods_carried(player(shark=1, saradomin_brew=1))[0] == "saradomin brew", "best food"
    p = player(saradomin_brew=1)
    assert not meals_ready(p), "a feast is not made of brews"
    # --- restores ---
    p = player(restore_potion=2, super_restore=3, prayer_potion=1)
    assert run(p, "drink restore")[1]["failed"] and p.count("restore potion") == 2, (
        "nothing drained: kept"
    )
    p.stat_drain = {"attack": 60, "magic": 5}
    run(p, "drink restore")
    assert p.stat_drain == {"attack": 60 - 39}, ("restore is partial", p.stat_drain)
    p.prayer_points = 0
    run(p, "drink super restore")
    sup = p.prayer_points
    assert p.stat_drain == {} and sup == 49 + 10, ("super restore clears all", sup)
    p.prayer_points = 0
    run(p, "drink prayer")
    assert sup > p.prayer_points * 1.5, ("and beats a prayer potion", p.prayer_points)
    # --- dragonfire and poison ---
    p = player(antifire=1, super_antifire=1, superantipoison=1)
    fire = lambda: quiet(dragonfire_adjust, p, 30)[0]
    assert fire() == 45, "bare"
    run(p, "drink antifire")
    assert fire() == 10, "antifire"
    p.equipment["shield"] = "anti-dragon shield"
    assert fire() == 0, "with a shield"
    p.equipment["shield"] = None
    run(p, "drink super antifire")
    assert fire() == 0, "super alone"
    p.poison = 6
    run(p, "drink superantipoison")
    p.poison = 6
    quiet(tick_poison, p)
    assert p.poison == 0 and p.hp == p.max_hp, "poison kept off"
    q = player_from_json(player_to_json(p))
    assert q.potion_kills == p.potion_kills and len(q.potion_kills) == 3, "saved"
    for _ in range(POTION_KILLS):
        assert potion_on(p, "superfire"), "lasts"
        potions_wear_off(p)
    assert fire() == 45 and not p.potion_kills, "wears off"
    # --- combined potions ---
    p = player(torstol=1, super_combat=1, ranging_potion=1, magic_potion=1)
    run(p, "brew overload")
    assert p.inventory == {"overload": 4}, ("one torstol, four overloads", p.inventory)
    run(p, "drink overload")
    one = player(super_combat=1, ranging_potion=1, magic_potion=1)
    for i in list(one.inventory):
        run(one, "drink " + i)
    assert p.stat_boost == one.stat_boost and len(p.stat_boost) == 5, (
        "same as the three it is made of",
        (p.stat_boost, one.stat_boost),
    )
    assert run(
        player(95, torstol=1, super_combat=1, ranging_potion=1, magic_potion=1), "brew overload"
    )[1]["failed"], "95 is not enough"
    assert not [
        i
        for i in [*HIGH_POTIONS, *(m for n in HIGH_POTIONS for m in brew_needs(n))]
        if not [
            g for g in _item_guide(i)["get"] + _item_guide(i)["make"] if not g.startswith("Grand")
        ]
    ], "no potion or ingredient is for sale"


def test_a_refused_drink_costs_no_turn_auto_fights_use_the_right_ones():
    p = player(room="cow_field", restore_potion=1)
    run(p, "fight cow")
    hp, cur = p.hp, p.combat["cur"]
    run(p, "drink restore")
    assert p.hp == hp and p.combat["cur"] == cur, "no turn lost"
    p = player(overload=5, super_combat=5, antifire=5, super_restore=5)
    p.unlocks = ["auto potions"]
    kbd = new_monster(Player(), "king black dragon")
    quiet(auto_boost, p, kbd)
    assert (p.count("overload"), p.count("super combat"), p.count("antifire")) == (4, 5, 4), (
        "auto: overload and antifire once",
        p.inventory,
    )
    quiet(auto_boost, p, kbd)
    assert p.count("overload") == 4 and p.count("antifire") == 4, "auto: not twice"
    p.stat_drain = {"attack": 9}
    assert not quiet(auto_sip, p, kbd)[0], "auto: small drains wait"
    p.stat_drain = {"attack": 10}
    assert quiet(auto_sip, p, kbd)[0] and p.stat_drain == {}, "auto: restores"
    p.style = "ranged"
    p.stat_boost = {}
    p.style = "ranged"
    p.stat_boost = {}
    p.inventory = {"super combat": 2, "ranging potion": 2}
    quiet(auto_boost, p, kbd)
    assert p.inventory == {"super combat": 2, "ranging potion": 1}, (
        "auto: fits the style",
        p.inventory,
    )
