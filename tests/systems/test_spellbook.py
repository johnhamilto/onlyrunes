"""The list of spells: what each needs, what is missing, how often you can cast it."""

from __future__ import annotations

import json

import pytest
from helpers import do, output, player

from onlyrunes.core.tables import SPELLS
from onlyrunes.systems.character.spells import cmd_spells, runes_short
from onlyrunes.systems.skills.magic import cmd_cast
from onlyrunes.web.api import web_offers, web_suggest


def _mage(level=50, **runes):
    p = player("varrock_square", level)
    p.inventory = {f"{rune} rune": n for rune, n in runes.items()}
    return p


def _line(p, spell):
    return next(x for x in output(cmd_spells, p, "").splitlines() if x.strip().startswith(spell))


def test_it_counts_casts_and_shows_levels():
    p = _mage(air=7, law=9, fire=5)
    assert "2\u00a0casts" in _line(p, "varrock teleport"), "the scarcest rune decides"
    assert "0\u00a0casts" in _line(p, "lumbridge teleport")
    assert "level\u00a059" in _line(p, "fire blast")


def test_a_staff_supplies_its_rune():
    p = _mage(mind=3)
    assert runes_short(p, {"air rune": 1, "mind rune": 4}) == {"air rune": 1, "mind rune": 1}
    p.equipment["weapon"] = "staff of air"
    assert runes_short(p, {"air rune": 1, "mind rune": 3}) == {}
    assert "3\u00a0casts" in _line(p, "wind strike")


def test_it_can_be_narrowed_and_follows_the_book():
    p = _mage()
    law = output(cmd_spells, p, "law rune")
    assert "varrock teleport" in law and "fire strike" not in law
    assert "No spell or rune" in output(cmd_spells, p, "moon")
    p.spellbook = "lunar"
    assert "vengeance" in output(cmd_spells, p, "") and "fire strike" not in output(
        cmd_spells, p, ""
    )


def test_a_failed_cast_says_what_is_missing():
    p = _mage(air=2, law=1)
    out = output(cmd_cast, p, "varrock teleport")
    assert "You are out of fire runes, and you need more air runes (you have 2)." in " ".join(
        out.split()
    )
    assert p.location == "varrock_square" and p.count("law rune") == 1


@pytest.mark.usefixtures("in_browser")
def test_a_tapped_spell_offers_the_cast_or_the_missing_runes():
    def offers(p, spell):
        return [offer["cmd"] for offer in json.loads(web_offers(p, f"spell:{spell}"))]

    assert offers(_mage(air=3, law=1), "varrock teleport") == [
        "examine varrock teleport",
        "examine fire rune",
    ]
    ready = _mage(air=3, law=1, fire=1, mind=1)
    assert offers(ready, "varrock teleport")[0] == "cast varrock teleport"
    assert offers(ready, "wind strike")[0] == "autocast wind strike"
    assert offers(_mage(10), "varrock teleport")[0].startswith("examine")
    hint = json.loads(web_suggest(_mage(air=3, law=1), "cast varrock teleport"))["hint"]
    assert "Short of 1 fire rune" in hint


def test_a_fight_says_how_many_casts_and_what_ran_out():
    p = _mage(60, air=6, fire=8, chaos=2)
    p.location = "cow_field"
    assert "runes for 2 casts of fire bolt" in " ".join(do(p, "autocast fire bolt").split())
    p.equipment["weapon"] = None
    started = " ".join(do(p, "fight cow").split())
    assert "2 casts of fire bolt" in started, started
    p.combat["cur"] = p.combat["hp"] = 10_000
    assert "1 cast of fire bolt left" in do(p, "attack")
    assert "last cast of fire bolt" in do(p, "attack")
    text = do(p, "attack")
    assert "You are out of" in text and "chaos runes" in text, text


def test_a_spell_can_be_examined():
    p = _mage(80, water=6)
    text = " ".join(do(p, "examine ice barrage").split())
    for words in ("Max hit 30", "freezes", "6 water", "4 death", "2 blood", "ancient spellbook"):
        assert words in text, f"{words}: {text}"
    assert "Takes you to Varrock Square" in do(p, "examine varrock teleport")
    assert all(SPELLS[n].get("note") for n in SPELLS if SPELLS[n].get("effect")), "effects told"
