"""Throne of Miscellania, and the kingdom that works while you adventure."""

from __future__ import annotations

from helpers import do, swordsman

from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.web.api import player_from_json, player_to_json


def test_from_the_quest_to_the_kingdoms_harvest():
    p = swordsman()
    p.location = "rellekka"
    do(p, "go misc")
    assert p.location == "miscellania", "the ship reaches Miscellania"
    out = do(p, "talk")
    assert quest_stage(p, "throne_of_miscellania") == "favor", (
        f"Vargas starts the quest: {out[:200]}"
    )
    out = do(p, "kingdom")
    assert "rule nothing" in out, f"no kingdom before the crown: {out[:150]}"
    p.add("maple logs", 10)
    p.add("raw tuna", 10)
    out = do(p, "talk")
    assert quest_stage(p, "throne_of_miscellania") == "complete" and p.kingdom is not None, (
        f"favor won, crowned regent: {out[:200]}"
    )
    assert not p.has("maple logs") and not p.has("raw tuna"), "tribute consumed"
    check_achievements(p)
    assert "regent" in p.achievements, "Regent achievement"

    # the kingdom works the action clock
    p.add("coins", 10000)
    do(p, "kingdom deposit 6000")
    assert p.kingdom["coffers"] == 6000, "coffers funded"
    do(p, "kingdom focus fish")
    assert p.kingdom["focus"] == "fish", "focus set"
    out = do(p, "collect")
    assert "bare" in out, f"nothing to collect yet: {out[:150]}"
    for _ in range(90):  # the world turns while you act
        do(p, "stats")
    tuna0 = p.count("raw tuna")
    cof0 = p.kingdom["coffers"]
    out = do(p, "collect")
    assert p.count("raw tuna") > tuna0, f"subjects gathered while you adventured: {out[:200]}"
    assert p.kingdom["coffers"] < cof0, (
        f"wages drawn from the coffers: {cof0} -> {p.kingdom['coffers']}"
    )
    out = do(p, "collect")
    assert "bare" in out, f"stockpile resets after collection: {out[:150]}"

    # kingdom survives the save
    q2 = player_from_json(player_to_json(p))
    assert q2.kingdom is not None and q2.kingdom["focus"] == "fish", "kingdom survives save/load"
