"""In a fight you play yourself: eating when hurt, and a potion when prayer runs low."""

from __future__ import annotations

import re

import pytest
from helpers import output, player, send

from onlyrunes.content.theatre.raid import _ACTS
from onlyrunes.systems.skills.potions import cmd_drink
from onlyrunes.systems.skills.prayer import cmd_pray

pytestmark = pytest.mark.usefixtures("in_browser")


def _praying(share, unlocks=("auto potions",), **items):
    p = player("cow_field", 99, **(items or {"prayer_potion": 2}))
    p.unlocks, p.active_prayers = list(unlocks), ["protect from melee"]
    send(p, "fight cow")
    p.combat["hp"] = p.combat["cur"] = 10**5
    p.prayer_points = p.prayer_max() * share
    return p


def test_a_potion_when_prayer_runs_low():
    p = _praying(0.2)
    t, _o = send(p, "attack")
    assert p.count("prayer potion") == 1 and "auto potions" in t, t
    assert p.prayer_points > 50 and p.combat, "and the fight goes on"
    send(p, "attack")
    assert p.count("prayer potion") == 1, "one is enough"
    p = _praying(0.2, super_restore=1)
    send(p, "attack")
    assert not p.has("super restore"), "a super restore will do"


@pytest.mark.parametrize("why", ["enough", "no unlock", "off", "no prayer on", "none left"])
def test_no_potion(why):
    p = _praying(0.5 if why == "enough" else 0.2, () if why == "no unlock" else ("auto potions",))
    if why == "off":
        p.auto_off = ["auto potions"]
    if why == "no prayer on":
        p.active_prayers = []
    if why == "none left":
        p.inventory.clear()
    before = dict(p.inventory)
    send(p, "attack")
    assert p.inventory == before, why


def test_reflexes_wait_while_a_sign_shows():
    p = player("tob_lobby", 99, shark=5, prayer_potion=2)
    p.quests["theatre_of_blood"] = "complete"
    p.unlocks, p.active_prayers = ["auto potions"], ["protect from magic"]
    send(p, "raid start normal")
    p.raid["done"], p.location = list(_ACTS)[:3], "tob_sotetseg"
    send(p, "fight sotetseg")
    p.combat["n"], p.hp, p.prayer_points = 4, 60, 10
    p.combat["defence"] = 10**6
    send(p, "attack")
    assert p.combat["tell"], "the red ball is coming"
    p.hp = 35
    send(p, "pray")  # free
    assert p.count("shark") == 5 and p.count("prayer potion") == 2, "nothing used up your answer"
    send(p, "brace")
    assert p.count("shark") + p.count("prayer potion") == 6, "one reflex once it is over"


def test_prayer_points_are_whole_numbers():
    p = player("lumbridge_church", 94, prayer_potion=2)
    p.prayer_points = 6.05714285714267
    said = output(cmd_drink, p, "prayer potion") + output(cmd_pray, p, "") + send(p, "stats")[0]
    said += output(cmd_pray, p, "recharge")
    assert "Prayer points: 41/94." in said and not re.search(r"\d\.\d{2,}", said), said
