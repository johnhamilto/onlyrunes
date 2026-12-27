"""Lunar Diplomacy, where you fight yourself, and the lunar spells it teaches."""

from __future__ import annotations

from helpers import do, flat, kill, kitted, swordsman

from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def _lunar_mage():
    p = swordsman()
    p.location = "lunar_isle"
    p.quests["lunar_diplomacy"], p.spellbook = "complete", "lunar"
    for rune, count in (
        ("astral", 30),
        ("death", 10),
        ("earth", 40),
        ("cosmic", 10),
        ("water", 10),
        ("fire", 10),
        ("law", 5),
    ):
        p.add(f"{rune} rune", count)
    return p


def test_the_quest_and_the_altar():
    p = swordsman()
    p.location = "rellekka"
    p.combat = None
    do(p, "go moon")
    assert p.location == "lunar_isle", "the moon-ship reaches Lunar Isle"
    out = do(p, "go dream")
    assert p.location == "lunar_isle" and "Lunar Diplomacy" in flat(out), (
        f"the dream refuses the unprepared: {flat(out)[:160]}"
    )
    out = do(p, "pray altar")
    assert p.spellbook == "standard" and "strangers" in out, (
        f"altar indifferent pre-quest: {out[-160:]}"
    )
    out = do(p, "talk")
    assert quest_stage(p, "lunar_diplomacy") == "dream", (
        f"Oneiromancer starts the trial: {out[:200]}"
    )
    assert "me" in room_monsters(p, "dream_world"), "'me' waits in the dream"
    do(p, "go dream")
    assert p.location == "dream_world", "the dream now admits you"
    mg0 = p.skills["magic"]
    won = kill(p, "me")
    assert won and quest_stage(p, "lunar_diplomacy") == "complete", "you out-fight yourself"
    assert (
        p.skills["magic"] - mg0 >= 15000
        and p.has("seal of passage")
        and p.count("astral rune") >= 30
    ), "magic xp + seal + astral runes granted"
    check_achievements(p)
    assert "dreamer" in p.achievements, "Dreamer achievement"
    p.location = "lunar_isle"
    out = do(p, "cast vengeance")
    assert "lunar spellbook" in out and not p.venge, (
        f"lunar spells refused on the standard book: {out[:160]}"
    )
    out = do(p, "pray altar")
    assert p.spellbook == "lunar", f"the altar opens the lunar book: {out[:200]}"


def test_vengeance_rebounds_once():
    p = _lunar_mage()
    out = do(p, "cast vengeance")
    assert p.venge, f"vengeance arms: {out[:150]}"
    # without defence even a cow lands a blow
    p.location = "cow_field"
    p.skills["defence"] = 0
    do(p, "fight cow")
    p.combat["cur"] = p.combat["hp"] = 10**4
    text = ""
    for _ in range(100):
        if not p.venge:
            break
        text += do(p, "attack")
    assert "rebounds" in text, "vengeance rebounds in combat"
    assert not p.venge, "vengeance is spent after one rebound"


def test_the_other_lunar_spells():
    p = _lunar_mage()
    p.poison = 3
    do(p, "cast cure me")
    assert p.poison == 0, "cure me clears poison"
    w0 = p.count("waterskin")
    do(p, "cast humidify")
    assert p.count("waterskin") == w0 + 4, "humidify condenses waterskins"

    # moonclan teleport
    p.location = "cow_field"
    do(p, "cast moonclan teleport")
    assert p.location == "lunar_isle", "moonclan teleport returns home"

    # altar toggles back
    do(p, "pray altar")
    assert p.spellbook == "standard", "altar swaps back to standard"


def test_the_shop_sells_astral_runes():
    p = kitted("lunar_isle", coins=5000)
    out = do(p, "buy astral rune 10")
    assert p.count("astral rune") >= 10, f"moonclan shop sells astral runes: {out[:150]}"
