"""World pushes back: ambushes, train focus, bird's nests, ambience."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import cmd_train
from onlyrunes.systems.character.sheets import cmd_inventory
from onlyrunes.systems.combat.victory import _award_combat_xp
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.gathering import cmd_chop
from onlyrunes.systems.skills.nests import NEST_LOOT
from onlyrunes.systems.world.happenings import REGION_AMBIENT
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_train_focus():
    p = Player("Trainee")
    for s in SKILLS:
        p.skills[s] = XP_TABLE[50]
    p.hp = p.max_hp
    out = run(dispatch, p, "train strength")
    assert p.train == "strength", ("train sets focus", out)
    xp0 = {s: p.skills[s] for s in ("attack", "strength", "defence")}
    run(_award_combat_xp, p, 30)
    assert (p.skills["strength"] > xp0["strength"]
          and p.skills["attack"] == xp0["attack"]
          and p.skills["defence"] == xp0["defence"]), "focused xp goes to strength"
    run(dispatch, p, "train shared")
    xp0 = {s: p.skills[s] for s in ("attack", "strength", "defence")}
    run(_award_combat_xp, p, 30)
    assert all(p.skills[s] > xp0[s] for s in xp0), "shared splits three ways"
    out = run(cmd_train, p, "sideways")
    assert "Train what?" in out, ("bad focus explained", out)
    out = run(cmd_train, p, "")
    assert "shared" in out, ("bare train shows current", out)
    p2 = deserialize(serialize(p))
    assert p2.train == "shared", "focus serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "train"})
    assert old.train == "shared", "old saves default shared"


def test_bird_s_nests():
    q = Player("Lumberjack")
    q.skills["woodcutting"] = XP_TABLE[60]
    q.add("rune axe")
    q.location = "edgeville"
    buf = ""
    got = False
    for _ in range(300):
        buf += run(cmd_chop, q, "yew")
        if "bird's nest" in buf:
            got = True
            break
    assert got, "nests fall eventually"
    assert any(q.has(i) for i, _ in NEST_LOOT), "nest gave a prize"
    q2 = Player("Batcher")
    q2.skills["woodcutting"] = XP_TABLE[60]
    q2.add("rune axe")
    q2.location = "edgeville"
    buf = ""
    for _ in range(30):
        buf += run(dispatch, q2, "chop yew 28")
        if "bird's nest" in buf:
            break
    assert "bird's nest" in buf, "nest visible mid-batch"


def test_ambushes():
    low = Player("Prey")
    low.hp = low.max_hp
    ambushed = False
    for _ in range(30):
        low.location = "edgeville"
        low.combat = None
        run(cmd_go, low, "down")           # hostile dungeon
        if low.combat is not None:
            ambushed = True
            break
    assert ambushed, "low levels get ambushed in dungeons"
    assert (low.combat is not None
          and low.combat["name"] in ROOMS["edgeville_dungeon"]["monsters"]), "ambush is a real fight"
    while low.combat is not None and low.hp > 0:
        run(dispatch, low, "flee")
        if low.hp <= 0:
            break
    big = Player("Apex")
    for s in SKILLS:
        big.skills[s] = XP_TABLE[99]
    big.hp = big.max_hp
    safe = True
    for _ in range(40):
        big.location = "edgeville"
        big.combat = None
        run(cmd_go, big, "down")
        if big.combat is not None:
            safe = False
            break
    assert safe, "maxed players are beneath notice"
    towny = Player("Towny")
    calm = True
    for _ in range(40):
        towny.location = "lumbridge_castle"
        towny.combat = None
        run(cmd_go, towny, "west")         # cow field: not hostile
        if towny.combat is not None:
            calm = False
            break
    assert calm, "towns and fields stay safe"
    boss_row = [m for m in ROOMS["gwd_entrance"].get("monsters", [])]
    assert boss_row == [], "gwd entrance hostile but empty of lurkers"


def test_ambience():
    amb = Player("Wanderer")
    for s in SKILLS:
        amb.skills[s] = XP_TABLE[99]     # no ambush noise
    amb.hp = amb.max_hp
    seen = False
    for _ in range(60):
        amb.location = "wilderness_edge"
        out = run(cmd_go, amb, "north")    # deep wilderness (Wilderness region)
        if any(l in out for l in REGION_AMBIENT["Wilderness"]):
            seen = True
            break
    assert seen, "ambient lines appear in the wastes"


def test_inventory_values():
    v = Player("Rich")
    v.add("rune platebody")
    out = run(cmd_inventory, v, "")
    assert "gp)" in out, ("inventory shows worth", out)
