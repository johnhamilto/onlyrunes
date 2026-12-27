"""God Wars Dungeon: kc gates, four generals' mechanics, godswords."""

import contextlib
import io

from onlyrunes.content.troll_country.god_wars import _kril_take_turn, _zilyana_take_turn
from onlyrunes.core.player import Player
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.combat.specials import do_special
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.skills.smithing import cmd_smith
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
        guard += 1
        run(dispatch, pl, "attack")


def test_gwd():
    p = Player("Tester")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style("melee").items():
        p.add(item)
        run(p.equip_item, item, True)
    p.add("swordfish", 800)
    p.location = "deep_wilderness"
    run(cmd_go, p, "chasm")
    settle(p)
    assert p.location == "gwd_entrance", "gwd reachable"
    out = run(cmd_look, p, "")
    assert "kill count" in out, ("look shows kc", out)
    run(cmd_go, p, "bandos")
    settle(p)                        # ambush kills grant kc; pin it for the check
    p.gwd_kc["bandos"] = 0
    out = run(cmd_go, p, "door")
    assert (p.location == "bandos_stronghold"
          and "0/10" in out), ("door sealed at 0 kc", out)
    guard = 0
    while p.gwd_kc.get("bandos", 0) < 10 and guard < 900:
        guard += 1
        if p.combat is None:
            if p.hp < 50 and p.has("swordfish"):
                run(dispatch, p, "eat swordfish")
            else:
                run(dispatch, p, "fight spiritual warrior")
        else:
            run(dispatch, p, "attack")
    assert p.gwd_kc.get("bandos", 0) >= 10, ("kc earned", str(p.gwd_kc))
    out = run(cmd_go, p, "door")
    assert (p.location == "graardor_arena"
          and "drinks" in out), ("door opens and consumes kc", out)
    assert p.gwd_kc["bandos"] < 10, "kc consumed"
    p.hp = p.max_hp
    run(dispatch, p, "fight general graardor")
    n = 0
    while p.combat is not None and p.hp > 0 and n < 500:
        if p.hp < 55 and p.has("swordfish"):
            run(dispatch, p, "eat swordfish")
        else:
            run(dispatch, p, "attack")
        n += 1
    assert p.combat is None and p.hp > 0, ("graardor slain", f"hp={p.hp} n={n}")
    assert "general graardor" in p.bosses, "graardor in bosses"
    kree = new_monster(Player(), "kree'arra")
    assert kree.get("flying") is True, "kree flying flag"
    p.hp = p.max_hp
    run(cmd_pray, p, "protect from melee")
    kril = new_monster(Player(), "k'ril tsutsaroth")
    buf = ""
    for _ in range(80):
        buf += run(_kril_take_turn, p, kril)
        if "STRAIGHT THROUGH" in buf:
            break
        p.hp = p.max_hp
        if p.prayer_points < 20:
            p.prayer_points = p.prayer_max()
    assert "STRAIGHT THROUGH" in buf, "kril smashes through prayer"
    p.active_prayers = []
    zil = new_monster(Player(), "commander zilyana")
    buf = run(_zilyana_take_turn, p, zil)
    assert "second strike" in buf, ("zilyana attacks twice", buf[-200:])
    # godsword assembly + specs
    p.add("godsword shard", 3)
    p.location = "varrock_west_bank"
    out = run(cmd_smith, p, "godsword")
    assert p.has("godsword blade"), ("blade forged", out)
    p.add("bandos hilt")
    run(cmd_smith, p, "bandos godsword")
    assert p.has("bandos godsword"), "bgs assembled"
    run(p.equip_item, "bandos godsword", True)
    p.spec_energy = 100
    g = new_monster(Player(), "hill giant")
    g["cur"] = 999
    g["hp"] = 999
    def0 = g["defence"]
    out = run(do_special, p, g)
    assert ("SHATTERS" in out
          and g["defence"] == def0 - 15), ("bgs spec shatters defence", out)
    p.add("godsword shard", 3)
    p.add("zamorak hilt")
    run(cmd_smith, p, "godsword")
    run(cmd_smith, p, "zamorak godsword")
    run(p.equip_item, "zamorak godsword", True)
    p.spec_energy = 100
    g2 = new_monster(Player(), "hill giant")
    g2["cur"] = 999
    g2["hp"] = 999
    out = run(do_special, p, g2)
    assert g2.get("stunned") is True, ("zgs freezes", out)
    buf = run(resolve_monster_hit, p, g2)
    assert "misses its turn" in buf, ("frozen foe misses its turn", buf)
    p.add("godsword shard", 3)
    p.add("saradomin hilt")
    run(cmd_smith, p, "godsword")
    run(cmd_smith, p, "saradomin godsword")
    run(p.equip_item, "saradomin godsword", True)
    p.spec_energy = 100
    p.hp = 30
    p.prayer_points = 5
    g3 = new_monster(Player(), "hill giant")
    g3["cur"] = 999
    g3["hp"] = 999
    out = run(do_special, p, g3)
    assert p.hp > 30 and p.prayer_points > 5, ("sgs heals", out)
    p2 = deserialize(serialize(p))
    assert p2.gwd_kc == p.gwd_kc, "gwd_kc serialized"
    old = deserialize({k: v for k, v in serialize(p).items()
                         if k != "gwd_kc"})
    assert old.gwd_kc == {}, "old saves default no kc"
