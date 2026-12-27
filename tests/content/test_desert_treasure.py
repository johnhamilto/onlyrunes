"""Desert Treasure: the four guardians, the altar and the Ancient Magicks."""

from __future__ import annotations

from helpers import champion, do, fight, output, rolls, settle

from onlyrunes.content.desert.desert_treasure import _DT_GUARDIANS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, ROOMS
from onlyrunes.systems.character.equipment import cmd_autocast
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.web.api import player_from_json, player_to_json


def test_the_quest_from_the_archaeologist_to_the_altar():
    p = champion()
    p.quests.pop("desert_treasure", None)
    p.location = "jaldraocht"
    out = do(p, "pray altar")
    assert "Archaeologist" in out or "Desert Treasure" in out, f"altar inert pre-quest: {out}"
    p.location = "sophanem"
    out = do(p, "talk")
    assert quest_stage(p, "desert_treasure") == "diamonds", f"archaeologist starts the hunt: {out}"
    for g, (_gem, room, _s) in _DT_GUARDIANS.items():
        assert g in room_monsters(p, room), f"{g} guards {room}"
    # save/load: guardians derive from quest state — no respawn bookkeeping,
    # and the shared map itself never holds them
    blob = player_to_json(p)
    p = player_from_json(blob)
    assert all(
        g in room_monsters(p, room) and g not in ROOMS[room]["monsters"]
        for g, (gem, room, _s) in _DT_GUARDIANS.items()
    ), "guardians respawn on load"
    for g, (gem, room, _s) in _DT_GUARDIANS.items():
        p.location = room
        settle(p)
        won, _ = fight(p, g, pray="magic")
        assert won and p.has(gem) and g not in room_monsters(p, room), f"{g} slain, {gem} taken"
        p.hp = p.max_hp
    p.location = "sophanem"
    out = do(p, "talk")
    assert quest_stage(p, "desert_treasure") == "pyramid", f"four diamonds move the quest: {out}"
    qp0 = quest_points(p)
    p.location = "jaldraocht"
    out = do(p, "pray altar")
    assert quest_stage(p, "desert_treasure") == "complete" and p.spellbook == "ancient", (
        f"the altar unlocks the ancients: {out}"
    )
    assert quest_points(p) == qp0 + 3, "+3 QP"
    assert not any(
        p.has(g) for g in ("smoke diamond", "ice diamond", "blood diamond", "shadow diamond")
    ), "diamonds consumed"

    # the ancient spellbook
    out = output(cmd_autocast, p, "ice blitz")
    assert p.autocast == "ice blitz", f"ice blitz castable on ancients: {out}"
    out = do(p, "pray altar")
    assert p.spellbook == "standard", f"altar swaps back to standard: {out}"
    out = output(cmd_autocast, p, "ice blitz")
    assert p.autocast != "ice blitz" or "ancient" in out, (
        f"standard book refuses ancient spells: {out}"
    )
    do(p, "pray altar")
    assert p.spellbook == "ancient", "and swaps forward again"
    # a fresh character can't touch the book
    q = champion("magic")
    out = output(cmd_autocast, q, "blood blitz")
    assert "ancient" in out.lower(), f"no quest, no ancients: {out}"


def test_what_each_ancient_blitz_does():
    mon = dict(MONSTERS["troll general"])
    mon["name"] = "troll general"
    mon["cur"] = mon["hp"]
    pz = champion("magic")
    pz.quests["desert_treasure"] = "complete"
    pz.spellbook = "ancient"
    output(cmd_autocast, pz, "ice blitz")

    with rolls(0.01):  # always hit, always proc
        out = output(resolve_player_hit, pz, mon)

    assert mon.get("stunned") is True, f"ice blitz freezes: {out}"
    mon.pop("stunned", None)
    output(cmd_autocast, pz, "blood blitz")
    pz.hp = 50
    with rolls(0.01):
        out = output(resolve_player_hit, pz, mon)

    assert pz.hp > 50, f"blood blitz heals: {out}"
    output(cmd_autocast, pz, "shadow blitz")
    att0 = mon["attack"]
    with rolls(0.01):
        out = output(resolve_player_hit, pz, mon)

    assert mon["attack"] <= att0 - 3, f"shadow blitz saps attack: {out}"
    output(cmd_autocast, pz, "smoke blitz")
    mon["cur"] = mon["hp"]
    with rolls(0.01):
        out = output(resolve_player_hit, pz, mon)

    assert "chokes" in out, f"smoke blitz chokes for extra: {out}"


def test_an_ancient_blitz_can_kill_a_boss():
    pk = champion("magic")
    pk.quests["desert_treasure"] = "complete"
    pk.spellbook = "ancient"
    output(cmd_autocast, pk, "ice blitz")
    pk.location = "vetion_rift"
    won, tv = fight(pk, "vet'ion", pray="melee")
    assert won, f"vet'ion falls to ice blitz: turns={tv}"


def test_the_spellbook_is_saved():
    ps = champion()
    ps.spellbook = "ancient"
    ps.quests["desert_treasure"] = "diamonds"
    ps.add("ice diamond")
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert (
        ps2.spellbook == "ancient"
        and ps2.quests.get("desert_treasure") == "diamonds"
        and ps2.has("ice diamond")
    ), "spellbook + stage + diamond survive"


def test_the_journal_says_where_it_starts():
    j = Player("J")
    out = output(cmd_quests, j, "")
    assert "Desert Treasure" in out and "start: the Archaeologist" in out, (
        "journal lists desert treasure"
    )
