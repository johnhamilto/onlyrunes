"""The northern isles: Throne of Miscellania (+ the kingdom's passive
production), Lunar Diplomacy (fight yourself), the third spellbook, and
Vengeance's combat rebound."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements
from onlyrunes.web.api import player_from_json, player_to_json


def do(p, cmd):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        dispatch(p, cmd)
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", b.getvalue())


def flat(s):
    return " ".join(s.split())


def maxed(name):
    p = Player(name)
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.add("dragon scimitar")
    p.equip_item("dragon scimitar", silent=True)
    p.style = "melee"
    p.attack_type = "crush"
    p.hp = p.max_hp
    return p


def kill(p, mon, cap=250):
    do(p, f"fight {mon}")
    n = 0
    while p.combat is not None and n < cap:
        p.hp = p.max_hp
        do(p, "attack")
        n += 1
    return p.combat is None


def test_throne_of_miscellania():
    p = maxed("Regent")
    p.location = "rellekka"
    do(p, "go misc")
    assert p.location == "miscellania", "the ship reaches Miscellania"
    out = do(p, "talk")
    assert quest_stage(p, "throne_of_miscellania") == "favor", (
        "Vargas starts the quest",
        out[:200],
    )
    out = do(p, "kingdom")
    assert "rule nothing" in out, ("no kingdom before the crown", out[:150])
    p.add("maple logs", 10)
    p.add("raw tuna", 10)
    out = do(p, "talk")
    assert quest_stage(p, "throne_of_miscellania") == "complete" and p.kingdom is not None, (
        "favor won, crowned regent",
        out[:200],
    )
    assert not p.has("maple logs") and not p.has("raw tuna"), "tribute consumed"
    check_achievements(p)
    assert "regent" in p.achievements, "Regent achievement"
    # --- the kingdom works the action clock ---
    p.add("coins", 10000)
    do(p, "kingdom deposit 6000")
    assert p.kingdom["coffers"] == 6000, "coffers funded"
    do(p, "kingdom focus fish")
    assert p.kingdom["focus"] == "fish", "focus set"
    out = do(p, "collect")
    assert "bare" in out, ("nothing to collect yet", out[:150])
    for _ in range(90):  # the world turns while you act
        do(p, "stats")
    tuna0 = p.count("raw tuna")
    cof0 = p.kingdom["coffers"]
    out = do(p, "collect")
    assert p.count("raw tuna") > tuna0, ("subjects gathered while you adventured", out[:200])
    assert p.kingdom["coffers"] < cof0, (
        "wages drawn from the coffers",
        f"{cof0} -> {p.kingdom['coffers']}",
    )
    out = do(p, "collect")
    assert "bare" in out, ("stockpile resets after collection", out[:150])
    # --- kingdom survives the save ---
    q2 = player_from_json(player_to_json(p))
    assert q2.kingdom is not None and q2.kingdom["focus"] == "fish", "kingdom survives save/load"
    # --- Lunar Diplomacy ---
    p.location = "rellekka"
    p.combat = None
    do(p, "go moon")
    assert p.location == "lunar_isle", "the moon-ship reaches Lunar Isle"
    out = do(p, "go dream")
    assert p.location == "lunar_isle" and "Lunar Diplomacy" in flat(out), (
        "the dream refuses the unprepared",
        flat(out)[:160],
    )
    out = do(p, "pray altar")
    assert p.spellbook == "standard" and "strangers" in out, (
        "altar indifferent pre-quest",
        out[-160:],
    )
    out = do(p, "talk")
    assert quest_stage(p, "lunar_diplomacy") == "dream", (
        "Oneiromancer starts the trial",
        out[:200],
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
    # --- the lunar spellbook ---
    p.location = "lunar_isle"
    out = do(p, "cast vengeance")
    assert "lunar spellbook" in out and not getattr(p, "venge", False), (
        "lunar spells refused on the standard book",
        out[:160],
    )
    out = do(p, "pray altar")
    assert p.spellbook == "lunar", ("the altar opens the lunar book", out[:200])
    p.add("astral rune", 30)
    p.add("death rune", 10)
    p.add("earth rune", 40)
    p.add("cosmic rune", 10)
    p.add("water rune", 10)
    p.add("fire rune", 10)
    p.add("law rune", 5)
    out = do(p, "cast vengeance")
    assert getattr(p, "venge", False), ("vengeance arms", out[:150])
    # the rebound fires in combat (drop defence so the cow can land a blow)
    p.location = "cow_field"
    p.skills["defence"] = 0
    saw_venge = False
    for _ in range(20):
        if saw_venge or not getattr(p, "venge", False):
            break
        do(p, "fight cow")
        n = 0
        while p.combat is not None and n < 40:
            p.hp = p.max_hp
            out = do(p, "attack")
            if "rebounds" in out:
                saw_venge = True
            n += 1
    assert saw_venge, "vengeance rebounds in combat"
    assert not getattr(p, "venge", False), "vengeance is spent after one rebound"
    # cure me + humidify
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
    # --- the moonclan store stocks the runes ---
    p.add("coins", 5000)
    out = do(p, "buy astral rune 10")
    assert p.count("astral rune") >= 10, ("moonclan shop sells astral runes", out[:150])
