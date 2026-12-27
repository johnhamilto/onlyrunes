"""Food: the best first, by itself when you are badly hurt, unless you turn that off."""

from __future__ import annotations

import json

from helpers import do, output, player, send

from onlyrunes.systems.combat import fight as fight_module
from onlyrunes.systems.combat import quickfight
from onlyrunes.systems.combat.quickfight import fight_auto
from onlyrunes.web.actions import web_room_actions


def _hungry_fighter():
    p = player("cow_field", 40, swordfish=5, coins=100)
    do(p, "fight cow")
    p.combat["cur"] = p.combat["hp"] = 10**4
    p.hp = max(2, int(p.max_hp * 0.2))
    return p


def test_autoeat_when_badly_hurt():
    p5 = _hungry_fighter()
    assert p5.combat is not None, "in combat for autoeat test"
    fish0 = p5.count("swordfish")
    out = do(p5, "attack")
    assert "autoeat" in out and p5.count("swordfish") < fish0, (
        f"autoeat kicks in when badly hurt: {out[-300:]}"
    )
    assert p5.hp > p5.max_hp * 0.2 or p5.combat is None, "autoeat healed"


def test_autoeat_can_be_turned_off():
    p5 = _hungry_fighter()
    out = do(p5, "autoeat off")
    assert "OFF" in out, f"autoeat toggles off in combat: {out[:200]}"
    p5.hp = max(2, int(p5.max_hp * 0.2))
    fish1 = p5.count("swordfish")
    out = do(p5, "attack")
    assert "autoeat:" not in out and p5.count("swordfish") == fish1, (
        f"no reflex eating when off: {out[-200:]}"
    )
    p5.combat = None
    out = do(p5, "autoeat on")
    assert "ON" in out, f"autoeat toggles back on: {out[:200]}"


def test_a_reflex_meal_takes_a_turn_by_hand(in_browser, monkeypatch):
    p, hits = player("cow_field", 60, shark=5), []
    monkeypatch.setattr(fight_module, "resolve_monster_hit", lambda p, m: hits.append(1))
    send(p, "fight cow")
    p.combat["cur"] = p.combat["hp"] = 10**6
    p.hp = 10
    hits.clear()
    send(p, "attack")
    assert len(hits) == 2 and p.count("shark") == 4, f"by hand: the foe hits again: {len(hits)}"


def test_a_reflex_meal_takes_a_turn_in_an_auto_fight(in_browser, monkeypatch):
    p, hits, swings = player("cow_field", 60, shark=4), [], []

    def deadly_swing(p, m):
        swings.append(1)
        m["cur"] = 0
        return "won"

    monkeypatch.setattr(quickfight, "resolve_monster_hit", lambda p, m: hits.append(1))
    monkeypatch.setattr(quickfight, "resolve_player_hit", deadly_swing)
    p.hp = 10
    output(fight_auto, p, "cow", {})
    assert len(hits) == 1 and len(swings) == 1 and p.count("shark") == 3, (
        f"auto: a meal, a hit, then the swing: {(hits, swings)}"
    )


def test_the_best_food_goes_first(in_browser):
    p = player("cow_field", 40)
    p.inventory.update({"cooked shrimp": 5, "shark": 5, "lobster": 5})
    p.hp = 5
    send(p, "eat")
    assert p.count("shark") == 4, f"eat picks the best food: {p.inventory}"
    p.hp = 5
    send(p, "eat shrimp")
    assert p.count("cooked shrimp") == 4, "a named food still wins"
    send(p, "fight cow")
    acts = json.loads(web_room_actions(p))[0]["actions"]
    assert any(x["cmd"] == "eat shark" for x in acts), f"eat button offers the best food: {acts}"
    p.hp = 5
    send(p, "eat")
    assert p.count("shark") == 3, f"eat in a fight picks the best food: {p.inventory}"
