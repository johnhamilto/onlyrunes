"""Construction — the 22nd skill: sawmill, house, furniture perks, home tp."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.house.building import cmd_build, cmd_home
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.skills.smithing import cmd_smith
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.travel import cmd_rest
from onlyrunes.systems.world.walking import cmd_go


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_construction():
    assert "construction" in SKILLS and len(SKILLS) >= 22, "construction registered"
    assert "construction cape" in ITEMS, "construction cape"
    p = Player("Tester")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[70]
    p.hp = p.max_hp
    # --- sawmill ---
    p.location = "grand_exchange"
    run(cmd_go, p, "mill")
    assert p.location == "sawmill", "sawmill reachable"
    p.add("logs", 6)
    p.add("oak logs", 25)
    p.add("coins", 3000)
    p.add("logs", 6)
    p.add("oak logs", 25)
    p.add("coins", 3000)
    p.add("logs", 6)
    p.add("oak logs", 25)
    p.add("coins", 3000)
    out = run(dispatch, p, "saw logs 6")
    assert p.count("plank") == 6, ("batch sawing planks", out)
    run(dispatch, p, "saw oak logs 25")
    assert p.count("oak plank") >= 21, "oak planks sawn"
    coins_after = p.count("coins")
    assert coins_after < 3000 + 25, "sawmill charges"
    # --- house + build ---
    p.location = "rimmington"
    run(cmd_go, p, "house")
    assert p.location == "your_house", "house reachable"
    out = run(cmd_build, p, "")
    assert "portal chamber" in out and "oak bed" in out, ("build menu lists perks", out)
    while p.has("hammer"):
        p.take("hammer")  # starter kit includes one
    out = run(cmd_build, p, "crude chair")
    assert "You need a hammer" in out, ("build needs hammer", out)
    p.add("hammer")
    xp0 = p.skills["construction"]
    run(cmd_build, p, "crude chair")
    assert "crude chair" in p.house and p.skills["construction"] > xp0, "chair built + xp"
    xp0 = p.skills["construction"]
    p.add("plank", 2)
    out = run(cmd_build, p, "crude chair")
    assert p.house.count("crude chair") == 1 and p.skills["construction"] > xp0, (
        "rebuilding gives xp, not a second chair",
        out,
    )
    p.add("steel bar", 2)
    p.add("gold bar", 2)
    p.add("law rune", 25)
    p.add("steel bar", 2)
    p.add("gold bar", 2)
    p.add("law rune", 25)
    p.add("steel bar", 2)
    p.add("gold bar", 2)
    p.add("law rune", 25)
    for f in ("oak bed", "workbench", "kitchen range", "chapel altar", "portal chamber"):
        run(cmd_build, p, f)
    assert len(p.house) == 6, ("all furniture built", str(p.house))
    # --- perks ---
    p.hp = 5
    p.prayer_points = 1
    out = run(cmd_rest, p, "")
    assert p.hp == p.max_hp and p.prayer_points == p.prayer_max(), (
        "home bed full rest incl prayer",
        out,
    )
    p.add("raw trout")
    out = run(cmd_cook, p, "raw trout")
    assert not p.has("raw trout"), ("cook at home", out)
    p.add("bronze bar")
    out = run(cmd_smith, p, "bronze dagger")
    assert p.has("bronze dagger"), ("smith at home workbench", out)
    p.prayer_points = 0
    run(cmd_pray, p, "altar")
    assert p.prayer_points == p.prayer_max(), "pray at home altar"
    out = run(cmd_home, p, "")
    assert "already home" in out, ("already home msg", out)
    p.location = "canifis"
    out = run(cmd_home, p, "")
    assert p.location == "your_house", ("home teleport works", out)
    # --- gates + persistence ---
    q = Player("F2P")
    q.location = "your_house"
    out = run(cmd_build, q, "crude chair")
    assert "members skill" in out, ("construction members-gated", out)
    q2 = Player("Low")
    q2.members = True
    q2.location = "your_house"
    q2.add("hammer")
    q2.add("oak plank", 10)
    q2.add("hammer")
    q2.add("oak plank", 10)
    out = run(cmd_build, q2, "oak bed")
    assert "level 10" in out, ("level gate", out)
    q2.location = "lumbridge_castle"
    out = run(cmd_home, q2, "")
    assert "no portal chamber" in out, ("home gated on portal", out)
    out = run(cmd_look, p, "")
    assert "furniture:" in out and "portal chamber" in out, ("look lists furniture", out)
    p2 = deserialize(serialize(p))
    assert p2.house == p.house, "house serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "house"})
    assert old.house == [], "old saves default no house"
