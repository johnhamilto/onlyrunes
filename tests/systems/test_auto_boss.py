"""Auto-fights: food on the way, bosses after ten kills, and where a run ends."""

from __future__ import annotations

import json

import pytest
from helpers import kitted, output, play_out, player, send

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.tables import BROTHERS, ROOMS
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.web.actions import web_room_actions
from onlyrunes.web.api import web_command

pytestmark = pytest.mark.usefixtures("in_browser")


def _home(monster):
    return next(name for name, room in ROOMS.items() if monster in room.get("monsters", []))


def _auto_fighter(foe, food, level=70, kills=0):
    p = kitted(_home(foe), level)
    p.inventory = dict(food)
    p.equipment.update({"weapon": "dragon scimitar", "body": "rune platebody"})
    p.kill_log, p.unlocks = {foe: kills}, ["auto boss"]
    return p


def test_it_eats_and_survives():
    for _ in range(20):
        text, _failed = play_out(_auto_fighter("hellhound", {"lobster": 200}), "fight hellhound 5")
        assert "ate " in text, "auto-fight eats during fights"
        assert "slain" not in text, "and survives"


def test_it_stops_when_the_food_runs_out():
    texts = [
        play_out(_auto_fighter("hellhound", {"lobster": 4}, 85), "fight hellhound 5")[0]
        for _ in range(60)
    ]
    assert any("out of food" in text for text in texts), "stops when the food runs out"


def test_autoeat_off_is_respected():
    for _ in range(20):
        p = _auto_fighter("hellhound", {"lobster": 200})
        p.autoeat = False
        text, _failed = play_out(p, "fight hellhound 5")
        assert "ate " not in text, "autoeat off is respected in fights"


def _labels(p):
    return [x["cmd"] for x in json.loads(web_room_actions(p))[0]["actions"]]


_AUTO = {"fight giant mole auto 5", "fight giant mole auto all"}


def test_the_tenth_kill_unlocks_a_boss():
    p = _auto_fighter("giant mole", {"shark": 20}, 99, kills=9)
    t, _failed = play_out(p, "fight giant mole 5")
    assert "9/10" in t and p.combat is not None, f"nine kills: still a manual fight: {t[:300]}"
    p.combat["cur"] = 1
    while p.combat:
        t = json.loads(web_command(p, "attack"))["text"]
    assert "can be auto-fought!" in t and p.kill_log["giant mole"] == 10, (
        f"tenth kill unlocks it: {t[-300:]}"
    )
    assert set(_labels(p)) >= _AUTO, f"the button appears: {_labels(p)}"
    p.kill_log["giant mole"] = 9
    assert not _AUTO & set(_labels(p)), "and not before"


def test_a_boss_run_is_as_long_as_you_ask():
    p = _auto_fighter("giant mole", {"shark": 60}, 99, kills=10)
    play_out(p, "fight giant mole 7")
    assert p.kill_log["giant mole"] == 17 and p.combat is None, (
        f"boss runs go on for as long as asked: {p.kill_log}"
    )


def test_poison_and_drains_end_with_the_run():
    q = _auto_fighter("scorpia", {"shark": 40}, 99, kills=10)
    play_out(q, "fight scorpia 5")
    assert not q.poison and not q.frozen, "no poison left over"
    p = player("cow_field")
    p.stat_drain = {"attack": 9}
    output(fight_auto, p, "cow")
    assert not p.stat_drain, "drains end with an auto-fight kill"


def test_the_barrows_brothers():
    p = kitted("barrows_mounds", spade=1, shark=100)
    p.equipment.update({"weapon": "abyssal whip", "body": "rune platebody"})
    p.attack_type = "slash"
    assert play_out(p, "dig auto")[1] and not p.barrows, "Barrows needs the unlock"
    p.unlocks = ["auto boss"]
    p.kill_log = {b: 10 for b in BROTHERS}
    t, bad = play_out(p, "dig auto")
    assert len(p.barrows) == 6 and "loot" in t, f"dig auto clears the mounds: {t[-300:]}"
    assert "CHEST" in play_out(p, "loot")[0], "then the chest opens"


@pytest.mark.parametrize(
    ("ask", "want"), [("auto all", 28), ("auto", 28), ("auto 50", 50), ("10", 10)]
)
def test_an_open_ended_run_ends_with_the_task(ask, want):
    p = _auto_fighter("hellhound", {"shark": 50}, 99)
    p.slayer_task = SlayerTask(monster="hellhound", amount=30, remaining=28)
    send(p, f"fight hellhound {ask}")
    assert p.auto["count"] == want, f"count with 28 left, asking {ask}: {p.auto}"


def test_off_task_it_has_no_end():
    p = _auto_fighter("hellhound", {"shark": 50}, 99)
    p.slayer_task = SlayerTask(monster="cow", amount=30, remaining=30)
    send(p, "fight hellhound all")
    assert p.auto["count"] is None, "off task it has no end"
