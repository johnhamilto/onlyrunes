"""Tests: construction training, contracts, hardwoods, and which ammo fits."""

import contextlib
import io
import json

import pytest

from onlyrunes.core.gear import AMMO, ammo_fits, launcher
from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS
from onlyrunes.core.term import XP_RATE, strip_ansi
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.house.building import FURNITURE, SAW
from onlyrunes.systems.house.upgrades import plank_xp
from onlyrunes.web.api import player_from_json, player_to_json, web_autostep, web_command
from onlyrunes.web.suggest import web_suggest

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room, lvl=1, **inv):
    p = Player("T")
    p.members, p.location = True, room
    for s in SKILLS:
        p.skills[s] = XP_TABLE[lvl]
    p.hp = p.max_hp
    for k, v in inv.items():
        p.inventory[k.replace("_", " ")] = v
    return p


def cmd(p, line):
    r = json.loads(web_command(p, line))
    text, failed = r["text"], r.get("failed")
    for _ in range(28):  # 'all' goes on: a pack's worth will do
        if r["auto"]:
            r = json.loads(web_autostep(p))
            text += r["text"]
    if r["auto"]:
        text += json.loads(web_command(p, "stop"))["text"]
    return strip_ansi(text), failed


def shoot(weapon, ammo, **inv):
    p = player("cow_field", 99, **inv)
    p.style = "ranged"
    p.equipment["weapon"], p.equipment["ammo"] = weapon, ammo
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = player_attack(p, new_monster(Player(), "cow"))
    return p, r, strip_ansi(out.getvalue())


def test_every_level_can_reach_the_next_one():
    levels = sorted(f[0] for f in FURNITURE.values())
    assert levels[0] == 1, "something to build at level 1"
    p = player("your_house", 40, oak_plank=20, hammer=1)
    xp0 = p.skills["construction"]
    t, bad = cmd(p, "build oak larder all")
    assert (
        p.count("oak plank") == 4
        and not bad
        and p.skills["construction"] - xp0 == 2 * 480 * XP_RATE
    ), ("build all uses what you have", t)
    assert "need" in cmd(p, "build oak larder")[0], "then says what is missing"
    # --- hardwoods ---
    p = player("tai_bwo_wannai", 99, bronze_axe=1, coins=10000)
    cmd(p, "chop teak all")
    cmd(p, "chop mahogany all")
    cmd(p, "chop teak all")
    cmd(p, "chop mahogany all")
    assert p.has("teak logs") and p.has("mahogany logs"), "teak and mahogany"
    n = p.count("mahogany logs")
    p.location = "sawmill"
    cmd(p, "saw mahogany logs all")
    assert p.count("mahogany plank") == min(n, 10000 // 375), ("hardwood planks", str(p.inventory))
    assert "level 35" in cmd(player("tai_bwo_wannai", 20, bronze_axe=1), "chop teak")[0], (
        "too low for teak"
    )
    fee = {k: v[1] for k, v in SAW.items()}
    assert all(ITEMS[pl]["value"] - ITEMS[l]["value"] - f <= 60 for l, (pl, f) in SAW.items()), (
        "sawing never pays more than a small profit"
    )


def test_contracts():
    p = player("falador_square", 70, mahogany_plank=500, steel_bar=50, hammer=1)
    assert cmd(p, "contract fix")[1] and cmd(p, "contract go")[1], "no job yet"
    assert not cmd(p, "contract")[1], "status is not a failure"
    was, xp0 = p.location, p.skills["construction"]
    cmd(p, "contract new")
    job = p.carpentry["job"]
    assert job["town"] != was and job["tier"] == "expert", "the job is in another town"
    assert not cmd(p, "contract new")[1] and p.carpentry["job"] == job, "asking twice keeps the job"
    assert cmd(p, "contract fix")[1], "cannot fix from here"
    p = player_from_json(player_to_json(p))
    cmd(p, "contract go")
    p.combat = None
    cmd(p, "contract fix")
    assert (
        p.count("mahogany plank") == 500 - job["planks"]
        and p.skills["construction"] - xp0 == (140 * job["planks"] + 2750) * XP_RATE
        and cmd(p, "contract fix")[1]
    ), "the saved job pays once"
    p.location = "ardougne"
    assert not cmd(p, "contract new novice")[1] and p.carpentry["job"]["tier"] == "novice", (
        "lower tier on request"
    )
    cmd(p, "contract drop")
    p.carpentry["points"] = 530
    cmd(p, "contract buy outfit")
    assert p.carpentry["outfit"] and plank_xp(p, 100) == 105, "the outfit adds 5%"
    assert not cmd(p, "contract buy crate")[1] and p.carpentry["points"] == 5, "a crate"
    assert cmd(p, "contract buy crate")[1], "too poor for another"
    low = player("varrock_square", 5)
    assert cmd(low, "contract new expert")[1], "tier needs its level"
    old = json.loads(player_to_json(low))
    del old["carpentry"]
    assert not cmd(player_from_json(json.dumps(old)), "contract")[1], "older saves load"
    for line in ("contract ", "contract new e", "build gn", "saw te", "contract buy "):
        r = json.loads(web_suggest(player("ardougne", 80, teak_logs=3), line))
        assert r["suggest"], (f"suggestions for {line!r}", str(r))


def test_ammunition():
    fits = lambda w, x: ammo_fits(w, x)
    assert fits("shortbow", "bronze arrow") and not fits("rune crossbow", "rune arrow"), (
        "arrows in bows only"
    )
    assert fits("rune crossbow", "runite bolts") and not fits("magic shortbow", "runite bolts"), (
        "bolts in crossbows only"
    )
    assert not fits("rune crossbow", "dragon bolts") and fits("zaryte crossbow", "dragon bolts"), (
        "dragon bolts need a better crossbow"
    )
    assert not fits("shortbow", "rune arrow") and fits("yew shortbow", "rune arrow"), (
        "weak bows take weak arrows"
    )
    st = lambda i: ITEMS[i]["equip"]["rstr"]
    assert st("dragon bolts") > st("runite bolts") > st("adamant bolts"), (
        "dragon beats runite beats adamant"
    )
    bows = [w for w in ITEMS if launcher(w)]
    assert all(launcher(w) == "self" or any(fits(w, x) for x in AMMO) for w in bows), (
        "every launcher has ammo"
    )
    p, r, t = shoot("magic shortbow", "runite bolts")
    assert r is None and "nothing your magic shortbow can fire" in t, ("a bow refuses bolts", t)
    p, r, t = shoot("magic shortbow", "runite bolts", steel_arrow=5, rune_arrow=9)
    assert r and p.equipment["ammo"] == "rune arrow" and p.count("runite bolts") == 1, (
        "and loads the best arrows instead",
        t,
    )
    p, r, t = shoot("zaryte crossbow", "dragon bolts", dragon_bolts=3)
    assert r and p.count("dragon bolts") == 2, "the zaryte crossbow uses bolts"
    assert p.equip_bonus("rstr") == 122, "strength counts only when it fits"
    p.equipment["weapon"] = "toxic blowpipe"
    assert p.equip_bonus("rstr") == 40, "bolts give the blowpipe nothing"
    p, r, t = shoot("shortbow", "bronze arrow")
    assert r and p.equipment["ammo"] is None, "the last arrow is fired"
    p = player(
        "cow_field",
        99,
        zaryte_crossbow=1,
        dragon_bolts=50,
        runite_bolts=50,
        magic_shortbow=1,
        rune_arrow=50,
    )
    cmd(p, "gear ranged")
    assert (p.equipment["weapon"], p.equipment["ammo"]) == ("zaryte crossbow", "dragon bolts"), (
        "gear picks a matching pair"
    )
    p = player("cow_field", 99, zaryte_crossbow=1, magic_shortbow=1, rune_arrow=50)
    cmd(p, "gear ranged")
    assert (p.equipment["weapon"], p.equipment["ammo"]) == ("magic shortbow", "rune arrow"), (
        "no bolts: the bow wins"
    )
