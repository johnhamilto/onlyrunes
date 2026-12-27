"""Farming patches: 'farm <seed>', watering, trees, gardeners and the page's buttons."""

from __future__ import annotations

import json

import pytest
from helpers import finish, player, send

from onlyrunes.core.term import XP_RATE
from onlyrunes.systems.world.clock import pass_time
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_one_command_does_the_whole_patch():
    p = player("falador_park", ranarr_seed=2)
    t, o = send(p, "farm ranarr")
    assert p.farm and p.count("ranarr seed") == 1, f"plants: {t}"
    _at, n = p.actions, 0
    while p.count("grimy ranarr") == 0 and n < 200:
        t, o = send(p, "farm ranarr")
        n += 1
    assert 32 <= n <= 34, f"65 actions take about 33: {n}"
    assert p.has("ranarr seed") and not p.farm, f"picked, and not sown again yet: {t}"
    send(p, "farm ranarr")
    assert not p.has("ranarr seed") and p.farm, "sown again in the next action"
    assert not o["failed"], "watering is not a failure"
    t, _o = send(p, "farm guam")
    assert "water the ranarr" in t, f"another crop's name still waters what grows: {t}"
    p.farm["falador_park:herb"]["at"] = -999
    t, o = send(p, "farm herb")
    assert "harvest" in t and "no more seeds" in t and not p.farm and not o["failed"], (
        f"last seed gone: picks, then says so: {t}"
    )
    assert send(p, "farm herb")[1]["failed"], "empty and no seed fails"
    for line in ("farm flarg", "farm cadantine"):
        assert send(player("falador_park", 50, cadantine_seed=1), line)[1]["failed"], (
            f"{line} fails"
        )
    assert send(player("varrock_square", ranarr_seed=1), "farm ranarr")[1]["failed"], (
        "no patch fails"
    )
    assert not send(p, "farm")[1]["failed"], "bare farm lists"


def test_another_seed_can_follow_a_harvest():
    p = player("varrock_square", 70, yew_seed=1, maple_seed=2, magic_seed=1)
    send(p, "farm maple")
    p.farm["varrock_square:tree"]["at"] = -9999
    t, o = send(p, "farm yew")  # any tree's name picks what is ready
    assert p.has("maple logs") and p.has("yew seed") and not p.farm and not o["failed"], t
    assert "'farm yew', 'farm maple'" in t and "magic" not in t, f"what you could plant: {t}"
    offered = [b["cmd"] for e in json.loads(web_room_actions(p)) for b in e["actions"]]
    assert {"farm yew", "farm maple"} <= set(offered), f"a button for each: {offered}"
    send(p, "farm yew")
    assert p.farm["varrock_square:tree"]["seed"] == "yew seed"
    assert send(player("varrock_square", 70, magic_seed=1), "farm magic")[1]["failed"], "level 75"


def test_a_run_ends_with_the_seeds():
    p = player("catherby", guam_seed=3)
    t, o = send(p, "farm guam all")
    t += finish(p, o)[1]
    assert (
        not p.has("guam seed") and not p.farm and p.count("grimy guam") >= 9 and "watered guam" in t
    ), f"all: three crops, then stops: {t}"


def test_trees_grow_slowly_and_pay_at_the_end():
    p = player("varrock_square", magic_seed=1)
    send(p, "farm magic")
    xp = p.skills["farming"]
    send(p, "farm magic")
    assert p.skills["farming"] == xp, "no xp for watering a tree"
    p.farm["varrock_square:tree"]["at"] = -9999
    send(p, "farm tree")
    assert (
        p.skills["farming"] - xp == int(13768.3 * XP_RATE) and 10 <= p.count("magic logs") <= 20
    ), f"grown tree: {p.skills['farming'] - xp}"
    assert "acorn" in send(player("varrock_square", acorn=1), "farm oak")[0], "oak means acorn"
    p = player("falador_park", willow_seed=1)
    send(p, "farm willow")
    assert list(p.farm) == ["falador_park:tree"], "two patches, one name"


def test_a_gardener_is_hired_once():
    p = player("falador_park", 19, coins=10**6, ranarr_seed=5)
    assert send(p, "hire gardener")[1]["failed"] and p.coins == 10**6, "level is checked"
    p = player("falador_park", 40, coins=4999)
    assert send(p, "hire gardener")[1]["failed"] and not p.gardeners, "fee is checked"
    p = player("falador_park", 40, coins=12000)
    assert not send(p, "hire")[1]["failed"] and p.coins == 12000, "asking is free"
    send(p, "hire gardener")
    assert p.coins == 7000 and send(p, "hire gardener")[1]["failed"] and p.coins == 7000, (
        "hired once"
    )


def test_gardeners_work_from_the_bank():
    p = player("falador_park", 40, coins=12000)
    send(p, "hire gardener")
    p.bank = {"ranarr seed": 3, "cadantine seed": 2, "acorn": 4}
    xp = p.skills["farming"]
    for _ in range(400):
        pass_time(p)
    assert p.bank.get("cadantine seed") == 2 and p.bank["acorn"] == 4, "only what you could plant"
    assert "ranarr seed" not in p.bank and 9 <= p.bank["grimy ranarr"] <= 15, (
        f"ate the seeds, banked the herbs: {p.bank}"
    )
    assert p.skills["farming"] == xp and not p.crops, "no farming xp"
    assert not p.farm, "your own patch stays free"
    q = player_from_json(player_to_json(p))
    assert q.gardeners == p.gardeners and q.garden_haul == p.garden_haul, "saved"
    assert (
        "Your gardeners put" in send(p, "gardeners")[0]
        and "Your gardeners put" not in send(p, "gardeners")[0]
    ), "report once"


def test_seeds_are_banked_together():
    p = player("varrock_west_bank", guam_seed=4, bread=1)
    send(p, "deposit seeds")
    assert not p.has("guam seed") and p.has("bread"), "deposit seeds"


def test_a_gardener_at_home_needs_a_garden():
    assert send(player("your_house", coins=10**6), "hire gardener")[1]["failed"], (
        "home needs the garden"
    )


def test_every_farming_button_works_where_it_is_shown():
    p = player("falador_park", coins=10**6, ranarr_seed=2, acorn=1, mole_claw=2)
    for e in json.loads(web_room_actions(p)):
        for b in e["actions"]:
            if b["cmd"].split()[0] in ("farm", "hire", "wyson"):
                r = player_from_json(player_to_json(p))
                t, o = send(r, b["cmd"])
                assert not o["failed"], f"button {b['cmd']}: {t}"
