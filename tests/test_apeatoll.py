"""Ape Atoll / Monkey Madness: the sail route, Garkor's greegree chain,
the Marim disguise gate, the rooftop course, and the Jungle Demon."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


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
    p.add("rune scimitar")
    p.equip_item("rune scimitar", silent=True)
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


def test_quest_start_the_sail_route():
    p = maxed("Gnomefriend")
    p.location = "tree_gnome_stronghold"
    out = do(p, "talk narnode")
    assert quest_stage(p, "monkey_madness") == "squad", ("Narnode starts the quest", out[:200])
    do(p, "go sail")
    if p.combat:
        kill(p, p.combat["name"])
        p.location = "ape_atoll_beach"
    assert p.location == "ape_atoll_beach", "the ship reaches Ape Atoll"
    # --- Garkor's chain: squad -> bones -> greegree ---
    p.combat = None
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "bones", ("Garkor asks for monkey bones", out[:200])
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "bones" and "bones" in out.lower(), (
        "no bones yet: Garkor waits",
        out[:200],
    )
    won = kill(p, "monkey")
    assert won and p.has("monkey bones"), "a beach monkey falls"
    out = do(p, "talk garkor")
    assert quest_stage(p, "monkey_madness") == "demon" and p.has("monkey greegree"), (
        "bones become the greegree",
        out[:200],
    )
    # --- Marim is sealed to humans ---
    out = do(p, "go marim")
    assert p.location == "ape_atoll_beach" and "HUMAN" in flat(out), (
        "Marim refuses the undisguised",
        flat(out)[:160],
    )
    do(p, "equip monkey greegree")
    assert p.equipment.get("amulet") == "monkey greegree", "greegree worn (amulet slot)"
    out = do(p, "go marim")
    assert p.location == "marim", ("the disguise opens Marim", out[:120])
    # --- the rooftop agility course ---
    ag = Player("Vaulter")
    ag.members = True
    ag.skills["agility"] = XP_TABLE[40]
    ag.location = "marim"
    out = do(ag, "agility")
    assert "level 48" in out, ("course refuses under 48", out[:120])
    ax0 = p.skills["agility"]
    out = do(p, "agility")
    assert p.skills["agility"] > ax0, ("laps grant agility xp", out[:150])
    # --- the Jungle Demon ---
    tourist = maxed("Tourist")
    assert "jungle demon" not in room_monsters(tourist, "jungle_demon_lair"), (
        "demon hidden from non-questers"
    )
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
    # --- the lair stays sealed for outsiders ---
    tourist.location = "marim"
    out = do(tourist, "go temple")
    assert tourist.location == "marim" and "Monkey Madness" in flat(out), (
        "stairs sealed pre-quest",
        flat(out)[:160],
    )
    # --- marim archers are farmable, monkeys drop bones ---
    won = kill(p, "monkey archer")
    assert won, "monkey archers fightable in Marim"
