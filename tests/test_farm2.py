"""farm <seed>, trees, gardeners who work from the bank, and Wyson."""

import json

import pytest

from onlyrunes.content.asgarnia.wyson import WYSON_NEST
from onlyrunes.core.player import Player
from onlyrunes.core.term import XP_RATE, strip_ansi
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import player_from_json, player_to_json, web_autostep, web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def player(room, level=99, **items):
    p = Player("T")
    p.members, p.location = True, room
    for s in p.skills:
        p.skills[s] = XP_TABLE[level]
    p.hp = p.max_hp
    p.inventory = {i.replace("_", " "): q for i, q in items.items()}
    return p


def run(p, line):
    o = json.loads(web_command(p, line))
    return strip_ansi(o["text"]), o


def test_one_command_does_the_whole_patch_and_watering_doubles_the_sp():
    p = player("falador_park", ranarr_seed=2)
    t, o = run(p, "farm ranarr")
    assert p.farm and p.count("ranarr seed") == 1, ("plants", t)
    at, n = p.actions, 0
    while p.count("grimy ranarr") == 0 and n < 200:
        t, o = run(p, "farm ranarr")
        n += 1
    assert 32 <= n <= 34, ("65 actions take about 33", n)
    assert not p.has("ranarr seed") and p.farm, ("picked and sown again in one action", t)
    assert not o["failed"], "watering is not a failure"
    t, _o = run(p, "farm guam")
    assert "water the ranarr" in t, ("another crop's name still waters what grows", t)
    p.farm["falador_park:herb"]["at"] = -999
    t, o = run(p, "farm herb")
    assert "harvest" in t and "no more seeds" in t and not p.farm and not o["failed"], (
        "last seed gone: picks, then says so",
        t,
    )
    assert run(p, "farm herb")[1]["failed"], "empty and no seed fails"
    for line in ("farm flarg", "farm cadantine"):
        assert run(player("falador_park", 50, cadantine_seed=1), line)[1]["failed"], f"{line} fails"
    assert run(player("varrock_square", ranarr_seed=1), "farm ranarr")[1]["failed"], (
        "no patch fails"
    )
    assert not run(p, "farm")[1]["failed"], "bare farm lists"


def test_a_run_counts_plantings_and_ends_with_the_seeds():
    p = player("catherby", guam_seed=3)
    t, o = run(p, "farm guam all")
    steps = 0
    while o["auto"] and steps < 500:
        o = json.loads(web_autostep(p))
        t += strip_ansi(o["text"])
        steps += 1
    assert (
        not p.has("guam seed") and not p.farm and p.count("grimy guam") >= 9 and "watered guam" in t
    ), ("all: three crops, then stops", t)


def test_trees_slow_worth_it_no_xp_for_water_logs_at_the_end():
    p = player("varrock_square", magic_seed=1)
    run(p, "farm magic")
    xp = p.skills["farming"]
    run(p, "farm magic")
    assert p.skills["farming"] == xp, "no xp for watering a tree"
    p.farm["varrock_square:tree"]["at"] = -9999
    run(p, "farm tree")
    assert (
        p.skills["farming"] - xp == int(13768.3 * XP_RATE) and 10 <= p.count("magic logs") <= 20
    ), ("grown tree", p.skills["farming"] - xp)
    assert "acorn" in run(player("varrock_square", acorn=1), "farm oak")[0], "oak means acorn"
    assert list(
        (lambda q: (run(q, "farm willow"), q)[1])(player("falador_park", willow_seed=1)).farm
    ) == ["falador_park:tree"], "two patches, one name"


def test_gardeners():
    p = player("falador_park", 19, coins=10**6, ranarr_seed=5)
    assert run(p, "hire gardener")[1]["failed"] and p.coins == 10**6, "level is checked"
    p = player("falador_park", 40, coins=4999)
    assert run(p, "hire gardener")[1]["failed"] and not p.gardeners, "fee is checked"
    p = player("falador_park", 40, coins=12000)
    assert not run(p, "hire")[1]["failed"] and p.coins == 12000, "asking is free"
    run(p, "hire gardener")
    assert p.coins == 7000 and run(p, "hire gardener")[1]["failed"] and p.coins == 7000, (
        "hired once"
    )
    p.bank = {"ranarr seed": 3, "cadantine seed": 2, "acorn": 4}
    xp = p.skills["farming"]
    for _ in range(400):
        pass_time(p)
    assert p.bank.get("cadantine seed") == 2 and p.bank["acorn"] == 4, "only what you could plant"
    assert "ranarr seed" not in p.bank and 9 <= p.bank["grimy ranarr"] <= 15, (
        "ate the seeds, banked the herbs",
        p.bank,
    )
    assert p.skills["farming"] == xp and not p.crops, "no farming xp"
    assert not p.farm, "your own patch stays free"
    q = player_from_json(player_to_json(p))
    assert q.gardeners == p.gardeners and q.garden_haul == p.garden_haul, "saved"
    assert (
        "Your gardeners put" in run(p, "gardeners")[0]
        and "Your gardeners put" not in run(p, "gardeners")[0]
    ), "report once"
    p.location = "varrock_west_bank"
    p.inventory.update({"guam seed": 4, "bread": 1})
    run(p, "deposit seeds")
    assert not p.has("guam seed") and p.has("bread"), "deposit seeds"
    assert run(player("your_house", coins=10**6), "hire gardener")[1]["failed"], (
        "home needs the garden"
    )
    p = player("falador_park", mole_claw=2, mole_skin=3)
    run(p, "wyson 4")
    assert p.count("mole claw") + p.count("mole skin") == 1, "trades as many as asked"
    run(p, "wyson all")
    assert not p.has("mole skin") and set(p.inventory) <= set(WYSON_NEST) | {"bird's nest"}, (
        "and the rest, for seeds"
    )
    assert p.count("bird's nest") == 5, "one empty nest per part"
    assert run(p, "wyson all")[1]["failed"], "nothing left fails"
    assert run(p, "ge buy torstol seed")[1]["failed"], "a seed can be bought only after the first"


def test_page_buttons_all_work_where_they_are_shown():
    p = player("falador_park", coins=10**6, ranarr_seed=2, acorn=1, mole_claw=2)
    for e in json.loads(web_room_actions(p)):
        for b in e["actions"]:
            if b["cmd"].split()[0] in ("farm", "hire", "wyson"):
                r = player_from_json(player_to_json(p))
                t, o = run(r, b["cmd"])
                assert not o["failed"], (f"button {b['cmd']}", t)
