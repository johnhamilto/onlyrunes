"""Farming — the 21st skill: plant, grow on the action clock, harvest."""

import contextlib
import io
import json

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS
from onlyrunes.core.xp import MEMBERS_SKILLS, SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.economy.shops import cmd_shop
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.skills.farming import SEEDS, cmd_farm
from onlyrunes.systems.skills.patches import cmd_harvest, cmd_plant
from onlyrunes.systems.skills.skillcapes import cmd_skillcape
from onlyrunes.systems.skills.thieving import cmd_steal
from onlyrunes.systems.world.look import cmd_look
from onlyrunes.web.actions import web_room_actions


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def test_registration():
    assert "farming" in SKILLS and len(SKILLS) >= 21, "farming registered"
    assert "farming" in MEMBERS_SKILLS, "farming is members"
    assert "farming cape" in ITEMS, "farming cape exists"
    p = Player("Tester")
    p.members = True
    p.location = "lumbridge_farm"
    # --- gates ---
    q = Player("F2P")
    q.location = "lumbridge_farm"
    out = run(cmd_plant, q, "potato")
    assert "members skill" in out, ("farming members-gated", out)
    out = run(cmd_plant, p, "potato")
    assert "no potato seed" in out, ("plant needs the seed", out)
    p.add("potato seed", 2)
    p.add("ranarr seed")
    p.location = "falador_park"                # has a herb patch
    out = run(cmd_plant, p, "ranarr")
    assert "level 32" in out, ("level gate", out)
    p.location = "lumbridge_farm"
    # --- plant, grow, harvest ---
    out = run(cmd_plant, p, "potato")
    assert "sow the potato seed" in out and p.farm, ("planted", out)
    assert p.count("potato seed") == 1, "seed consumed"
    assert p.skills["farming"] > 0, "plant xp granted"
    out = run(cmd_plant, p, "potato")
    assert "already grows" in out, ("occupied patch refused", out)
    out = run(cmd_harvest, p, "")
    assert "isn't ready" in out, ("not ready yet", out)
    for _ in range(31):                        # the world turns
        run(dispatch, p, "look")
    out = run(cmd_look, p, "")
    assert "READY" in out, ("look shows READY", out)
    xp0 = p.skills["farming"]
    out = run(cmd_harvest, p, "")
    assert p.count("potato") >= 3, ("harvest yields potatoes", out)
    assert p.skills["farming"] > xp0, "harvest xp"
    assert not p.farm, "patch cleared"
    assert p.crops >= 3, "crops counted"
    # --- farm overview across the world ---
    p.add("guam seed"); p.add("cabbage seed")
    p.add("guam seed"); p.add("cabbage seed")
    p.skills["farming"] = XP_TABLE[40]
    p.location = "falador_park"
    run(cmd_plant, p, "guam")
    p.location = "catherby"
    run(cmd_plant, p, "cabbage")
    out = run(cmd_farm, p, "")
    assert "Falador Park" in out and "Catherby" in out, ("farm lists all patches", out)
    assert "actions to go" in out, ("farm shows countdown", out)
    # herb patch product feeds herblore
    for _ in range(46):
        run(dispatch, p, "look")
    p.location = "falador_park"
    run(cmd_harvest, p, "herb")
    assert p.has("grimy guam"), "herb patch gives grimy guam"
    # --- seed stall + shop ---
    p.location = "draynor_village"
    p.skills["thieving"] = XP_TABLE[40]
    got = False
    for _ in range(30):
        run(cmd_steal, p, "seed")
        if any(p.has(s) for s in SEEDS if s != "potato seed"):
            got = True
            break
    assert got, "seed stall yields seeds"
    p.location = "falador_park"
    out = run(cmd_shop, p, "")
    assert "potato seed" in out, ("farming shop stocked", out)
    # --- monster seed drops registered ---
    assert any(d[0] == "potato seed" for d in MONSTERS["goblin"]["drops"]), "goblins drop seeds"
    # --- web chips + serialization ---
    p.add("onion seed")
    run(cmd_plant, p, "onion")
    chips = json.loads(web_room_actions(p))
    names = " ".join(c["name"] for c in chips)
    assert "onion" in names, ("web patch chips", names)
    p2 = deserialize(serialize(p))
    assert (p2.farm == p.farm and p2.actions == p.actions
          and p2.crops == p.crops), "farm serialized"
    old = deserialize({k: v for k, v in serialize(p).items()
                         if k not in ("farm", "actions", "crops")})
    assert old.farm == {} and old.lvl("farming") >= 1, "old saves default clean"
    # --- cape at 99 ---
    p.skills["farming"] = XP_TABLE[99]
    p.add("coins", 99000)
    p.location = "draynor_village"
    run(cmd_skillcape, p, "farming")
    assert p.has("farming cape"), "farming cape purchasable"
