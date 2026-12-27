"""Monkey Madness: the ship, Garkor's greegree, Marim and the Jungle Demon."""

from __future__ import annotations

from helpers import do, flat, kill, swordsman

from onlyrunes.core.player import Player
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def test_the_quest():
    p = swordsman("rune scimitar")
    p.location = "tree_gnome_stronghold"
    out = do(p, "talk narnode")
    assert quest_stage(p, "monkey_madness") == "squad", f"Narnode starts the quest: {out[:200]}"
    do(p, "go sail")
    if p.combat:
        kill(p, p.combat["name"])
        p.location = "ape_atoll_beach"
    assert p.location == "ape_atoll_beach", "the ship reaches Ape Atoll"

    # Garkor's chain: squad -> bones -> greegree
    p.combat = None
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "bones", f"Garkor asks for monkey bones: {out[:200]}"
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "bones" and "bones" in out.lower(), (
        f"no bones yet: Garkor waits: {out[:200]}"
    )
    won = kill(p, "monkey")
    assert won and p.has("monkey bones"), "a beach monkey falls"
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "demon" and p.has("monkey greegree"), (
        f"bones become the greegree: {out[:200]}"
    )

    # Marim is sealed to humans
    out = do(p, "go marim")
    assert p.location == "ape_atoll_beach" and "HUMAN" in flat(out), (
        f"Marim refuses the undisguised: {flat(out)[:160]}"
    )
    do(p, "equip monkey greegree")
    assert p.equipment.get("amulet") == "monkey greegree", "greegree worn (amulet slot)"
    out = do(p, "go marim")
    assert p.location == "marim", f"the disguise opens Marim: {out[:120]}"

    ax0 = p.skills["agility"]
    out = do(p, "agility")
    assert p.skills["agility"] > ax0, f"laps grant agility xp: {out[:150]}"
    assert "jungle demon" in room_monsters(p, "jungle_demon_lair"), "demon bound for the quester"
    do(p, "go temple")
    assert p.location == "jungle_demon_lair", "the temple stairs open at the demon stage"
    at0 = p.skills["attack"]
    won = kill(p, "jungle demon")
    assert won and quest_stage(p, "monkey_madness") == "complete", (
        "Jungle Demon slain, quest complete"
    )
    assert p.skills["attack"] - at0 >= 20000 and p.has("dragon scimitar"), (
        "xp + dragon scimitar granted"
    )
    assert "jungle demon" not in room_monsters(p, "jungle_demon_lair"), "demon gone after the fall"
    check_achievements(p)
    assert "monkey_business" in p.achievements, "Monkey Business achievement"

    # marim archers are farmable, monkeys drop bones
    won = kill(p, "monkey archer")
    assert won, "monkey archers fightable in Marim"


def test_the_rooftop_course_needs_agility():
    ag = Player("Vaulter")
    ag.members = True
    ag.skills["agility"] = XP_TABLE[40]
    ag.location = "marim"
    out = do(ag, "agility")
    assert "level 48" in out, f"course refuses under 48: {out[:120]}"


def test_outsiders_see_no_demon_and_no_stairs():
    tourist = swordsman("rune scimitar")
    assert "jungle demon" not in room_monsters(tourist, "jungle_demon_lair"), (
        "demon hidden from non-questers"
    )
    tourist.location = "marim"
    out = do(tourist, "go temple")
    assert tourist.location == "marim" and "Monkey Madness" in flat(out), (
        f"stairs sealed pre-quest: {flat(out)[:160]}"
    )
