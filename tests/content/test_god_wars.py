"""The God Wars Dungeon: kill counts at the doors, and how the generals fight."""

from __future__ import annotations

import random

from helpers import champion, do, output, settle

from onlyrunes.content.troll_country.god_wars import _kril_take_turn, _zilyana_take_turn
from onlyrunes.core.player import Player
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go


def _raider():
    return champion(room="deep_wilderness", food="swordfish")


def test_a_door_opens_for_ten_kills():
    p = _raider()
    output(cmd_go, p, "chasm")
    settle(p)
    assert p.location == "gwd_entrance", "gwd reachable"
    out = output(cmd_look, p, "")
    assert "kill count" in out, f"look shows kc: {out}"
    output(cmd_go, p, "bandos")
    settle(p)  # ambush kills grant kc; pin it for the check
    p.gwd_kc["bandos"] = 0
    out = output(cmd_go, p, "door")
    assert p.location == "bandos_stronghold" and "0/10" in out, f"door sealed at 0 kc: {out}"

    random.seed(5)
    guard = 0
    while p.gwd_kc.get("bandos", 0) < 10 and guard < 900:
        guard += 1
        if p.combat is None:
            if p.hp < 50 and p.has("swordfish"):
                do(p, "eat swordfish")
            else:
                do(p, "fight spiritual warrior")
        else:
            do(p, "attack")
    assert p.gwd_kc.get("bandos", 0) >= 10, f"kc earned: {p.gwd_kc}"
    out = output(cmd_go, p, "door")
    assert p.location == "graardor_arena" and "drinks" in out, f"door opens and consumes kc: {out}"
    assert p.gwd_kc["bandos"] < 10, "kc consumed"

    random.seed(9)
    p.hp = p.max_hp
    do(p, "fight general graardor")
    n = 0
    while p.combat is not None and p.hp > 0 and n < 500:
        if p.hp < 55 and p.has("swordfish"):
            do(p, "eat swordfish")
        else:
            do(p, "attack")
        n += 1
    assert p.combat is None and p.hp > 0, f"graardor slain: hp={p.hp} n={n}"
    assert "general graardor" in p.bosses, "graardor in bosses"


def test_kreearra_flies():
    kree = new_monster(Player(), "kree'arra")
    assert kree.get("flying") is True, "kree flying flag"


def test_kril_hits_through_prayer():
    p = _raider()
    random.seed(3)
    p.hp = p.max_hp
    output(cmd_pray, p, "protect from melee")
    kril = new_monster(Player(), "k'ril tsutsaroth")
    buf = ""
    for _ in range(80):
        buf += output(_kril_take_turn, p, kril)
        if "STRAIGHT THROUGH" in buf:
            break
        p.hp = p.max_hp
        if p.prayer_points < 20:
            p.prayer_points = p.prayer_max()
    assert "STRAIGHT THROUGH" in buf, "kril smashes through prayer"


def test_zilyana_attacks_twice():
    p = _raider()
    zil = new_monster(Player(), "commander zilyana")
    buf = output(_zilyana_take_turn, p, zil)
    assert "second strike" in buf, f"zilyana attacks twice: {buf[-200:]}"


def test_the_kill_count_is_saved():
    p = _raider()
    p.gwd_kc = {"bandos": 7}
    p2 = deserialize(serialize(p))
    assert p2.gwd_kc == p.gwd_kc, "gwd_kc serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "gwd_kc"})
    assert old.gwd_kc == {}, "old saves default no kc"
