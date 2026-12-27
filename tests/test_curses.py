"""High prayers, the ancient curses, and The Temple at Senntisten."""

import contextlib
import io
import itertools
import json

import pytest

from onlyrunes.content.quests.temple_senntisten import _SEALS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BROTHERS, ITEMS, ROOMS
from onlyrunes.core.term import strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.auto_care import auto_pray
from onlyrunes.systems.combat.curses import _foe_cut
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.skills.crafting import CRAFT_RECIPES
from onlyrunes.web.api import player_from_json, player_to_json, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room, level=99, **items):
    p = Player("T")
    p.members, p.location, p.seen = True, room, set(ROOMS)
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp, p.prayer_points = p.max_hp, p.prayer_max()
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return " ".join(strip_ansi(o["text"]).split()), o["failed"]


def quiet(f, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = f(*args)
    return r, out.getvalue()


def test_boosts_do_not_add_up_and_rivals_switch_off():
    p = player("lumbridge_castle")
    for n in ("steel skin", "ultimate strength", "protect from magic"):
        run(p, "pray " + n)
    assert len(p.active_prayers) == 3, "different boosts run together"
    t, _f = run(p, "pray piety")
    assert sorted(p.active_prayers) == ["piety", "protect from magic"] and "steel skin" in t, (
        "piety replaces both",
        p.active_prayers,
    )
    run(p, "pray protect from melee")
    assert p.active_prayers == ["piety", "protect from melee"], "one protection at a time"
    p.active_prayers = ["burst of strength", "ultimate strength"]  # from an old save
    assert abs(p.prayer_mult("strength") - 1.15) < 1e-9, "an old stack counts once"
    assert run(player("lumbridge_castle", 69), "pray piety")[1] or not p.active_prayers == [
        "piety"
    ], "level 69 has no piety"
    p.style, p.equipment["weapon"], p.equipment["ammo"] = "ranged", "magic shortbow", "rune arrow"
    p.inventory["rune arrow"] = 99
    p.active_prayers = []
    m = new_monster(Player(), "cow")
    base = player_attack(p, m)
    p.active_prayers = ["rigour"]
    boost = player_attack(p, m)
    assert 1.15 < boost[2] / base[2] < 1.2 and boost[3] > base[3], (
        "rigour: accuracy and damage",
        (base, boost),
    )


def test_curses_stay_shut_until_the_quest():
    p = player("senntisten")
    assert run(p, "pray curses")[1] and run(p, "pray turmoil")[1] and not p.active_prayers, (
        "no curses yet"
    )
    assert "turmoil" not in run(p, "pray")[0], "the list shows one book"


def test_the_quest():
    p = player("nardah", 60, yew_logs=5, tinderbox=1, magic_logs=1, oak_logs=9)
    assert (
        "Desert Treasure" in run(p, "talk")[0]
        and quest_stage(p, "temple_senntisten") == "not_started"
    ), "needs Desert Treasure"
    p.quests["desert_treasure"] = "complete"
    q = player("nardah", 49)
    q.quests["desert_treasure"] = "complete"
    assert "prayer 50" in run(q, "talk")[0], "needs prayer 50"
    run(p, "talk")
    p.location = "digsite"
    assert run(p, "go temple")[1] or p.location == "digsite", "the temple is shut"
    run(p, "talk")
    run(p, "go temple")
    assert p.location == "senntisten", "then open"
    assert run(p, "ritual shadow blood ice smoke")[1], "no relics, no ritual"
    p.location = "ghorrock"
    assert "ice demon" not in room_monsters(p), "no demon behind the ice"
    assert run(p, "light oak logs")[1] and p.count("oak logs") == 9, "oak is too cool"
    assert run(p, "light magic logs")[1] and p.has("magic logs"), "one magic log is not enough"
    run(p, "light yew logs")
    assert not p.has("yew logs") and quest_stage(p, "temple_senntisten") == "thawed", (
        "ice melts for five"
    )
    p = player_from_json(player_to_json(p))
    assert "ice demon" in room_monsters(p), "the demon wakes"
    quiet(on_kill, p, "ice demon")
    quiet(on_kill, p, "ice demon")
    assert p.count("frostenhorn") == 1, "one horn"
    p.barrows = list(BROTHERS)[:4]
    quiet(on_kill, p, list(BROTHERS)[4])
    assert not p.has("barrows icon"), "five brothers: no icon"
    p.barrows = list(BROTHERS)[:5]
    quiet(on_kill, p, list(BROTHERS)[5])
    assert p.count("barrows icon") == 1, "six: icon"
    p.location = "senntisten"
    fit = [
        o
        for o in itertools.permutations(_SEALS)
        if o.index("blood") == o.index("shadow") + 1
        and o.index("ice") in (1, 2)
        and o[0] != "smoke"
    ]
    assert fit == [_SEALS], ("the clues allow exactly one order", fit)
    assert run(p, "ritual blood ice shadow smoke")[1] and p.has("frostenhorn"), (
        "a wrong order costs nothing"
    )
    xp = p.skills["prayer"]
    run(p, "ritual " + " ".join(_SEALS))
    assert (
        quest_stage(p, "temple_senntisten") == "complete"
        and not p.has("frostenhorn")
        and p.skills["prayer"] - xp == 50000
    ), "done"
    # --- the two books ---
    run(p, "pray steel skin")
    run(p, "pray curses")
    assert p.prayer_book == "curses" and not p.active_prayers, "swapping clears"
    p = player_from_json(player_to_json(p))
    assert p.prayer_book == "curses", "saved"
    assert run(p, "pray steel skin")[1], "regular prayers are away"
    assert run(p, "pray turmoil")[1], "level still counts"
    p.location = "varrock_square"
    assert run(p, "pray normal")[1] and p.prayer_book == "curses", "not anywhere"


def test_in_a_fight():
    p = player("lumbridge_castle")
    p.quests["temple_senntisten"], p.prayer_book = "complete", "curses"
    for n in ("leech attack", "leech strength", "deflect magic", "soul split"):
        run(p, "pray " + n)
    assert p.active_prayers == ["leech attack", "leech strength", "soul split"], (
        "leeches together, soul split over deflect",
        p.active_prayers,
    )
    run(p, "pray turmoil")
    assert p.active_prayers == ["soul split", "turmoil"], (
        "turmoil ends the leeches",
        p.active_prayers,
    )
    p.attack_type = "slash"
    p.equipment["weapon"] = "abyssal whip"
    m = new_monster(Player(), "cow")
    m.update(hp=10**6, cur=10**6, defence=100)
    p.hp = 20
    for _ in range(40):
        quiet(resolve_player_hit, p, m)
    assert p.hp > 40 and p.hp <= p.max_hp, ("soul split heals", p.hp)
    assert m["defence"] == 100 and _foe_cut(p, m, "defence") == 0.10, (
        "defence is taken in the fight only"
    )
    p.active_prayers = ["leech strength"]
    p.leeched = 0.05
    assert abs(p.prayer_mult("strength") - 1.10) < 1e-9, "a leech grows to 10%"
    p.active_prayers, p.hp = ["deflect melee"], 99
    m.update(attack=10**6, max_hit=60, atktype=["crush"])
    cur = m["cur"]
    lost = 0
    for _ in range(20):
        p.hp = 99
        p.prayer_points = 99
        quiet(resolve_monster_hit, p, m)
        lost += 99 - p.hp
    assert 0 < cur - m["cur"] <= lost / 5 and m["attack"] == 10**6, (
        "deflect halves and returns some",
        (cur - m["cur"], lost),
    )
    p.unlocks, p.active_prayers = ["auto prayer"], ["turmoil"]
    m["boss"] = True
    quiet(auto_pray, p, m)
    assert p.active_prayers == ["turmoil", "deflect melee"], (
        "auto prayer uses the deflect curse",
        p.active_prayers,
    )
    p.active_prayers = ["soul split"]
    quiet(auto_pray, p, m)
    assert p.active_prayers == ["soul split"], "and leaves soul split alone"
    p = player("lumbridge_castle")
    p.active_prayers, p.hp = ["redemption"], 9
    m = new_monster(Player(), "cow")
    m.update(attack=0, max_hit=1)
    quiet(resolve_monster_hit, p, m)
    assert p.hp >= 32 and p.prayer_points == 0 and not p.active_prayers, (
        "redemption fires once",
        p.hp,
    )


def test_the_small_fixes():
    assert run(player("varrock_square", 74, magic_logs=1, tinderbox=1), "light magic logs")[1], (
        "magic logs need 75"
    )
    v = lambda i: ITEMS[i]["value"]
    for n, (mat, q, _l, _x) in CRAFT_RECIPES.items():
        if "d'hide" in n:
            assert v(n) - q * v(mat) < 0.5 * v(n), (n + " is not a money machine", n)
    for room, rune in (("cosmic_altar", "cosmic rune"), ("lunar_isle", "astral rune")):
        p = player(room, rune_essence=1)
        run(p, "craftrune")
        assert p.has(rune), rune
