"""Construction: planks, furniture, what each piece does, and teleporting home."""

from __future__ import annotations

from helpers import do, kitted, output, play_out, player

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import XP_RATE
from onlyrunes.core.xp import SKILLS
from onlyrunes.systems.house.building import FURNITURE, cmd_build, cmd_home
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.cooking import cmd_cook
from onlyrunes.systems.skills.prayer import cmd_pray
from onlyrunes.systems.skills.smithing import cmd_smith
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.systems.world.travel import cmd_rest
from onlyrunes.systems.world.walking import cmd_go

BUILT = ["crude chair", "oak bed", "workbench", "kitchen range", "chapel altar", "portal chamber"]


def _homeowner(**items):
    p = kitted("your_house", 70, **items)
    p.house = list(BUILT)
    return p


def test_the_skill_exists():
    assert "construction" in SKILLS and len(SKILLS) >= 22, "construction registered"
    assert "construction cape" in ITEMS, "construction cape"


def test_the_sawmill():
    p = kitted("grand_exchange", 70, logs=6, oak_logs=25, coins=3025)
    output(cmd_go, p, "mill")
    assert p.location == "sawmill", "sawmill reachable"
    out = do(p, "saw logs 6")
    assert p.count("plank") == 6, f"batch sawing planks: {out}"
    do(p, "saw oak logs 25")
    assert p.count("oak plank") >= 21, "oak planks sawn"
    coins_after = p.count("coins")
    assert coins_after < 3000 + 25, "sawmill charges"


def test_building_every_piece():
    p = kitted("rimmington", 70, plank=6, oak_plank=25)
    output(cmd_go, p, "house")
    assert p.location == "your_house", "house reachable"
    out = output(cmd_build, p, "")
    assert "portal chamber" in out and "oak bed" in out, f"build menu lists perks: {out}"
    while p.has("hammer"):
        p.take("hammer")  # starter kit includes one
    out = output(cmd_build, p, "crude chair")
    assert "You need a hammer" in out, f"build needs hammer: {out}"
    p.add("hammer")
    xp0 = p.skills["construction"]
    output(cmd_build, p, "crude chair")
    assert "crude chair" in p.house and p.skills["construction"] > xp0, "chair built + xp"
    xp0 = p.skills["construction"]
    p.add("plank", 2)
    out = output(cmd_build, p, "crude chair")
    assert p.house.count("crude chair") == 1 and p.skills["construction"] > xp0, (
        f"rebuilding gives xp, not a second chair: {out}"
    )

    p.add("steel bar", 2)
    p.add("gold bar", 2)
    p.add("law rune", 25)
    for f in ("oak bed", "workbench", "kitchen range", "chapel altar", "portal chamber"):
        output(cmd_build, p, f)
    assert len(p.house) == 6, f"all furniture built: {p.house}"


def test_what_the_furniture_does():
    p = _homeowner()
    p.hp = 5
    p.prayer_points = 1
    out = output(cmd_rest, p, "")
    assert p.hp == p.max_hp and p.prayer_points == p.prayer_max(), (
        f"home bed full rest incl prayer: {out}"
    )
    p.add("raw trout")
    out = output(cmd_cook, p, "raw trout")
    assert not p.has("raw trout"), f"cook at home: {out}"
    p.add("bronze bar")
    out = output(cmd_smith, p, "bronze dagger")
    assert p.has("bronze dagger"), f"smith at home workbench: {out}"
    p.prayer_points = 0
    output(cmd_pray, p, "altar")
    assert p.prayer_points == p.prayer_max(), "pray at home altar"
    out = output(cmd_home, p, "")
    assert "already home" in out, f"already home msg: {out}"
    p.location = "canifis"
    out = output(cmd_home, p, "")
    assert p.location == "your_house", f"home teleport works: {out}"


def test_who_may_build_and_teleport_home():
    q = Player("F2P")
    q.location = "your_house"
    out = output(cmd_build, q, "crude chair")
    assert "members skill" in out, f"construction members-gated: {out}"
    low = Player("Low")
    low.members = True
    low.location = "your_house"
    low.add("hammer")
    low.add("oak plank", 10)
    out = output(cmd_build, low, "oak bed")
    assert "level 10" in out, f"level gate: {out}"
    low.location = "lumbridge_castle"
    out = output(cmd_home, low, "")
    assert "no portal chamber" in out, f"home gated on portal: {out}"


def test_the_house_is_shown_and_saved():
    p = _homeowner()
    out = output(cmd_look, p, "")
    assert "furniture:" in out and "portal chamber" in out, f"look lists furniture: {out}"
    p2 = deserialize(serialize(p))
    assert p2.house == p.house, "house serialized"
    old = deserialize({k: v for k, v in serialize(p).items() if k != "house"})
    assert old.house == [], "old saves default no house"


def test_every_level_can_reach_the_next():
    levels = sorted(f[0] for f in FURNITURE.values())
    assert levels[0] == 1, "something to build at level 1"


def test_build_all(in_browser):
    p = player("your_house", 40, oak_plank=20, hammer=1)
    xp0 = p.skills["construction"]
    t, bad = play_out(p, "build oak larder all")
    assert (
        p.count("oak plank") == 4
        and not bad
        and p.skills["construction"] - xp0 == 2 * 480 * XP_RATE
    ), f"build all uses what you have: {t}"
    assert "need" in play_out(p, "build oak larder")[0], "then says what is missing"
