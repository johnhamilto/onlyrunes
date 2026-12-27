"""The Temple at Senntisten: three relics and a ritual, for the ancient curses."""

from __future__ import annotations

import itertools

import pytest
from helpers import attempt, captured, player

from onlyrunes.content.quests.temple_senntisten import _SEALS
from onlyrunes.core.tables import BROTHERS
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.web.api import player_from_json, player_to_json

pytestmark = pytest.mark.usefixtures("in_browser")


def test_the_quest_and_the_two_books():
    p = player("nardah", 60, yew_logs=5, tinderbox=1, magic_logs=1, oak_logs=9)
    assert (
        "Desert Treasure" in attempt(p, "talk")[0]
        and quest_stage(p, "temple_senntisten") == "not_started"
    ), "needs Desert Treasure"
    p.quests["desert_treasure"] = "complete"
    q = player("nardah", 49)
    q.quests["desert_treasure"] = "complete"
    assert "prayer 50" in attempt(q, "talk")[0], "needs prayer 50"
    attempt(p, "talk")
    p.location = "digsite"
    assert attempt(p, "go temple")[1] or p.location == "digsite", "the temple is shut"
    attempt(p, "talk")
    attempt(p, "go temple")
    assert p.location == "senntisten", "then open"
    assert attempt(p, "ritual shadow blood ice smoke")[1], "no relics, no ritual"
    p.location = "ghorrock"
    assert "ice demon" not in room_monsters(p), "no demon behind the ice"
    assert attempt(p, "light oak logs")[1] and p.count("oak logs") == 9, "oak is too cool"
    assert attempt(p, "light magic logs")[1] and p.has("magic logs"), "one magic log is not enough"
    attempt(p, "light yew logs")
    assert not p.has("yew logs") and quest_stage(p, "temple_senntisten") == "thawed", (
        "ice melts for five"
    )
    p = player_from_json(player_to_json(p))
    assert "ice demon" in room_monsters(p), "the demon wakes"
    captured(on_kill, p, "ice demon")
    captured(on_kill, p, "ice demon")
    assert p.count("frostenhorn") == 1, "one horn"
    p.barrows = list(BROTHERS)[:4]
    captured(on_kill, p, list(BROTHERS)[4])
    assert not p.has("barrows icon"), "five brothers: no icon"
    p.barrows = list(BROTHERS)[:5]
    captured(on_kill, p, list(BROTHERS)[5])
    assert p.count("barrows icon") == 1, "six: icon"
    p.location = "senntisten"
    fit = [
        o
        for o in itertools.permutations(_SEALS)
        if o.index("blood") == o.index("shadow") + 1
        and o.index("ice") in (1, 2)
        and o[0] != "smoke"
    ]
    assert fit == [_SEALS], f"the clues allow exactly one order: {fit}"
    assert attempt(p, "ritual blood ice shadow smoke")[1] and p.has("frostenhorn"), (
        "a wrong order costs nothing"
    )
    xp = p.skills["prayer"]
    attempt(p, "ritual " + " ".join(_SEALS))
    assert (
        quest_stage(p, "temple_senntisten") == "complete"
        and not p.has("frostenhorn")
        and p.skills["prayer"] - xp == 50000
    ), "done"

    # the two books
    attempt(p, "pray steel skin")
    attempt(p, "pray curses")
    assert p.prayer_book == "curses" and not p.active_prayers, "swapping clears"
    p = player_from_json(player_to_json(p))
    assert p.prayer_book == "curses", "saved"
    assert attempt(p, "pray steel skin")[1], "regular prayers are away"
    assert attempt(p, "pray turmoil")[1], "level still counts"
    p.location = "varrock_square"
    assert attempt(p, "pray normal")[1] and p.prayer_book == "curses", "not anywhere"
