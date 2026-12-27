"""The Dagannoth Kings: each is weak to one style, and the others snipe at you."""

from __future__ import annotations

import pytest
from helpers import champion, fight, output

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, MONSTERS
from onlyrunes.systems.combat.formulas import accuracy
from onlyrunes.systems.combat.turns import monster_turn
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.records.achievements import earned_achievements


def _odds_against_rex(attack_bonus, defence_type):
    rex = MONSTERS["dagannoth rex"]
    attack = (99 + 9) * (attack_bonus + 64)
    return accuracy(attack, (rex["defence"] + 9) * (rex["dbonus"][defence_type] + 64))


def test_each_king_has_one_weakness():
    walled, open_ = _odds_against_rex(90, "slash"), _odds_against_rex(20, "magic")
    assert open_ > walled * 1.8, (
        f"magic doorway >> melee wall vs Rex: open={open_:.2f} walled={walled:.2f}"
    )
    sup = MONSTERS["dagannoth supreme"]
    assert sup["dbonus"]["slash"] < 30 and sup["dbonus"]["ranged"] >= 200, "supreme open to melee"
    pri = MONSTERS["dagannoth prime"]
    assert pri["dbonus"]["ranged"] < 30 and pri["dbonus"]["magic"] >= 200, "prime open to ranged"


def test_the_others_snipe_and_prayer_blocks_it():
    p7 = champion()
    mon = dict(MONSTERS["dagannoth rex"])
    mon["name"] = "dagannoth rex"
    mon["cur"] = mon["hp"]
    snipes = blocks = 0
    p7.active_prayers = ["protect from magic", "protect from missiles", "protect from melee"]
    for _ in range(300):
        p7.hp = p7.max_hp
        p7.prayer_points = 99
        out = output(monster_turn, p7, mon)
        if "REX barrels" in out or "PRIME rears" in out or "SUPREME wheels" in out:
            snipes += 1
            if "turns the ambush aside" in out:
                blocks += 1
    assert 30 <= snipes <= 110, f"snipes fire (~22%): {snipes}"
    assert blocks == snipes, f"matching prayer blocks every snipe: {blocks}/{snipes}"
    p7.active_prayers = []
    raw = 0
    for _ in range(200):
        p7.hp = p7.max_hp
        out = output(monster_turn, p7, mon)
        if "strikes from nowhere" in out:
            raw += 1
    assert raw > 5, f"unprayed snipes deal damage: {raw}"


@pytest.mark.parametrize(
    ("king", "style", "pray", "label"),
    [
        ("dagannoth rex", "magic", "melee", "Rex falls to magic"),
        ("dagannoth prime", "ranged", "magic", "Prime falls to arrows"),
        ("dagannoth supreme", "melee", "ranged", "Supreme falls to steel"),
    ],
)
def test_the_right_style_wins(king, style, pray, label):
    p = champion(style, "dks_lair")
    p.quests["fremennik_trials"] = "complete"
    won, turns = fight(p, king, pray)
    assert won, f"{label}: {turns}"
    assert turns < 200, f"{king} dies in a reasonable fight (waves): {turns}"


def test_all_three_are_an_achievement():
    pk = Player("Tester")
    pk.bosses = ["dagannoth rex", "dagannoth prime", "dagannoth supreme"]
    assert "king_slayer" in earned_achievements(pk), "Kingsbane achievement"


def test_the_rings_they_drop():
    seen = set()
    pd = champion()
    for _ in range(400):
        out = output(_roll_drops, pd, MONSTERS["dagannoth rex"])
        for it in ("berserker ring", "warrior ring", "dragon axe"):
            if it in out:
                seen.add(it)
    assert {"berserker ring", "warrior ring"} <= seen, (
        f"rex ring/axe drops appear over 400 kills: {seen}"
    )
    assert ITEMS["berserker ring"]["equip"]["str"] == 4, "berserker ring is a strength ring"
    assert ITEMS["dagannoth bones"].get("bury", (None,))[0] == "prayer", (
        "dagannoth bones bury for prayer"
    )
    pr = champion()
    pr.add("berserker ring")
    output(pr.equip_item, "berserker ring", True)
    assert pr.equipment.get("ring") == "berserker ring", "ring equips in ring slot"
