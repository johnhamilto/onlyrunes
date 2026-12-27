"""The four generals: kill counts, balance, drop rates, and what armour they drop."""

from __future__ import annotations

import collections
import random

import pytest
from helpers import best_hit, champion, do, fight, output, settle

from onlyrunes.content.troll_country.god_wars import _kril_take_turn, _zilyana_take_turn
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.victory import _roll_drops, on_kill
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.world.walking import cmd_go

# general: the style to fight in, the prayer to use, the god, the wing, the arena
GENERALS = {
    "general graardor": ("melee", "melee", "bandos", "bandos_stronghold", "graardor_arena"),
    "kree'arra": ("ranged", "ranged", "armadyl", "armadyl_eyrie", "kree_arena"),
    "k'ril tsutsaroth": ("melee", "melee", "zamorak", "zamorak_fortress", "kril_arena"),
    "commander zilyana": ("melee", "magic", "saradomin", "saradomin_encampment", "zilyana_arena"),
}
in_every_arena = pytest.mark.parametrize("name", GENERALS)


def test_kill_count():
    p = champion()
    p.location = "lumbridge_castle"
    output(on_kill, p, "spiritual warrior")
    assert p.gwd_kc.get("bandos", 0) == 0, f"no kc outside the dungeon: {p.gwd_kc}"
    p.location = "bandos_stronghold"
    settle(p)
    for _ in range(13):
        output(on_kill, p, "spiritual warrior")
    assert p.gwd_kc["bandos"] == 13, "kc accumulates past 10"
    out = output(cmd_go, p, "door")
    assert p.gwd_kc["bandos"] == 3 and p.location == "graardor_arena", (
        f"door consumes exactly 10: {out}"
    )
    output(cmd_go, p, "out")
    settle(p)  # ambush kills may add kc; pin it for the check
    p.gwd_kc["bandos"] = 3
    out = output(cmd_go, p, "door")
    assert p.location == "bandos_stronghold" and "3/10" in out, f"re-entry costs another 10: {out}"
    # auto-fight grants kc
    random.seed(11)
    p.hp = p.max_hp
    settle(p)
    out = do(p, "fight spiritual warrior 3")
    assert p.gwd_kc["bandos"] > 3, f"auto-fight grants kc: {p.gwd_kc}"
    # kc survives death
    kc_before = dict(p.gwd_kc)
    p.hp = 1
    output(handle_death, p)
    assert p.gwd_kc == kc_before, "kc survives death"
    # serialization mid-grind
    p2 = deserialize(serialize(p))
    assert p2.gwd_kc == p.gwd_kc, "kc round-trips"


@in_every_arena
def test_from_the_door_to_the_kill(name):
    style, pray, god, wing, _arena = GENERALS[name]
    q = champion(style, wing)
    q.gwd_kc = {god: 10}
    settle(q)
    output(cmd_go, q, "door")
    won, turns = fight(q, name, pray, eat_below=55)
    assert won, f"{name} slain ({style}, pray {pray}): turns={turns} hp={q.hp}"
    assert name in q.bosses, f"{name} logged as boss kill"


@in_every_arena
def test_most_tries_are_won(name):
    style, pray, _god, _wing, arena = GENERALS[name]
    wins = sum(fight(champion(style, arena), name, pray, eat_below=55)[0] for _ in range(10))
    assert wins >= 7, f"{name}: winnable but not free: {wins}/10 wins"


def test_all_four_are_an_achievement():
    p = Player("Tester")
    p.bosses = list(GENERALS)
    assert "god_slayer" in earned_achievements(p), "god_slayer achievement"


def test_kreearra_is_hard_to_reach_with_a_blade():
    q, kree = champion(), new_monster(Player(), "kree'arra")
    melee_max = best_hit(q, kree, 400)
    ranged_max = best_hit(champion("ranged"), kree, 400)
    assert melee_max <= ranged_max * 0.75, (
        f"flying halves melee vs kree: melee max {melee_max} vs ranged max {ranged_max}"
    )
    grounded = best_hit(q, new_monster(Player(), "hill giant"), 400)
    assert grounded > melee_max, f"grounded melee unaffected: {grounded} vs {melee_max}"


def test_how_often_kril_hits_through_prayer():
    q = champion()
    output(cmd_pray, q, "protect from melee")
    kril = new_monster(Player(), "k'ril tsutsaroth")
    smashes = 0
    random.seed(6)
    for _ in range(400):
        q.hp = q.max_hp
        q.prayer_points = q.prayer_max()
        buf = output(_kril_take_turn, q, kril)
        if "STRAIGHT THROUGH" in buf:
            smashes += 1
    rate = smashes / 400
    assert 0.18 < rate < 0.32, f"through-prayer rate ~25%: {rate:.0%}"


def test_zilyana_drains_prayer():
    q = champion()
    output(cmd_pray, q, "protect from melee")
    pp0 = q.prayer_points
    zil = new_monster(Player(), "commander zilyana")
    random.seed(7)
    output(_zilyana_take_turn, q, zil)
    drain = pp0 - q.prayer_points
    assert drain > 0, f"zilyana drains prayer twice: {drain}"


def test_what_graardor_drops():
    q, counts = champion(), collections.Counter()
    for _ in range(400):
        q.inventory.clear()
        output(_roll_drops, q, {"drops": MONSTERS["general graardor"]["drops"], "name": "graardor"})
        counts.update(q.inventory)
    shard_rate = counts["godsword shard"] / 400
    hilt_rate = counts["bandos hilt"] / 400
    assert 0.18 < shard_rate < 0.32, f"shard rate ~25%: {shard_rate:.1%}"
    assert 0.02 < hilt_rate < 0.09, f"hilt rate ~5%: {hilt_rate:.1%}"
    assert counts["big bones"] == 400, "big bones always"


def test_the_armour_and_its_levels():
    low = Player("Low")
    low.members = True
    low.add("bandos chestplate")
    out = output(low.equip_item, "bandos chestplate")
    assert "defence level 65" in out, f"bandos needs def 65: {out}"
    low.add("armadyl chestplate")
    out = output(low.equip_item, "armadyl chestplate")
    assert "ranged level 70" in out, f"armadyl needs ranged 70: {out}"
    melee_bis = best_gear_for_style("melee")
    ranged_bis = best_gear_for_style("ranged")
    assert ITEMS[melee_bis.get("weapon", "")]["equip"].get("two_handed"), (
        f"melee BIS weapon is a top-tier 2h: {melee_bis.get('weapon')}"
    )
    assert ranged_bis.get("body") == "masori body", (
        f"masori is ranged BIS body: {ranged_bis.get('body')}"
    )
