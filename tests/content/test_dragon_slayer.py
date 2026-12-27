"""Dragon Slayer: the guildmaster, three map pieces, a ship, and Elvarg."""

from __future__ import annotations

import random

from helpers import do, kitted, output, wear_best

from onlyrunes.content.quests.dragon_slayer import MAP_PIECES
from onlyrunes.content.quests.searching import cmd_search
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.victory import on_kill
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.saves import deserialize, serialize
from onlyrunes.systems.world.travel import cmd_travel
from onlyrunes.systems.world.walking import cmd_go


def _adventurer(stage):
    p = kitted(level=80)
    p.quests["dragon_slayer"] = stage
    return p


def test_the_quest_up_to_the_ship():
    p = kitted(level=80)
    p.add("rune platebody")
    out = output(p.equip_item, "rune platebody")
    assert "Dragon Slayer" in out, f"rune platebody blocked pre-quest: {out}"
    p.take("rune platebody")

    # guildmaster refuses without QP
    p.location = "varrock_gate"
    out = output(cmd_go, p, "guild")
    assert p.location == "champions_guild", f"guild room reachable: {out}"
    out = output(cmd_talk, p, "")
    assert "quest points" in out.lower(), f"guildmaster refuses at 0 qp: {out}"
    assert quest_stage(p, "dragon_slayer") == "not_started", "quest not started"

    # earn 12 qp, start the quest
    for q in ["romeo_juliet", "vampyre_slayer", "ernest_chicken"]:  # 5+3+4 = 12
        p.quests[q] = "complete"
    assert quest_points(p) == 12, f"quest_points == 12: {quest_points(p)}"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "started", f"quest starts at 12 qp: {out}"
    assert "Dragon Slayer" in out, f"start banner: {out}"

    # crandor locked before the ship
    p.location = "port_sarim"
    out = output(cmd_go, p, "crandor")
    assert p.location == "port_sarim", f"crandor locked (go): {out}"
    assert "Dragon Slayer" in out, f"lock message mentions quest: {out}"
    out = output(cmd_travel, p, "crandor")
    assert p.location == "port_sarim", f"crandor locked (travel): {out}"

    # oziach: shield + stage maps
    p.location = "oziach_hut"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "maps", f"stage -> maps: {out}"
    assert p.has("anti-dragon shield"), "got anti-dragon shield"

    # the three map pieces
    p.location = "melzars_maze"
    out = output(cmd_search, p, "")
    assert p.has("melzar's map piece"), f"melzar piece: {out}"
    p.location = "draynor_manor"
    out = output(cmd_search, p, "")
    assert p.has("lozar's map piece"), f"lozar piece: {out}"
    out = output(on_kill, p, "goblin")
    assert p.has("wormbrain's map piece"), f"wormbrain piece: {out}"

    # klarense: needs materials, then sells the ship
    p.location = "port_sarim"
    out = output(cmd_talk, p, "")
    assert "2,000 coins" in out, f"klarense lists needs: {out}"
    assert quest_stage(p, "dragon_slayer") == "maps", "still stage maps"
    p.add("coins", 2500)
    p.add("steel bar", 2)
    p.add("hammer")
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "dragon_slayer") == "sail", f"stage -> sail: {out}"
    assert not any(p.has(i) for i in MAP_PIECES), "map pieces consumed"
    assert p.count("coins") == 525, f"coins consumed: {p.count('coins')}"
    assert not p.has("steel bar"), "bars consumed"


def test_elvarg_and_the_reward():
    p = _adventurer("sail")
    p.location = "port_sarim"
    p.add("anti-dragon shield")
    out = output(cmd_go, p, "crandor")
    assert p.location == "crandor", f"crandor open at stage sail: {out}"
    out = output(cmd_go, p, "caldera")
    assert p.location == "elvarg_lair", f"reach elvarg's lair: {out}"

    # crandor is hostile — fight off any ambush before facing the dragon
    while p.combat is not None and p.hp > 0:
        do(p, "attack")

    # gear up like a real endgame player and fight for real
    p.hp = p.max_hp
    wear_best(p)

    output(p.equip_item, "anti-dragon shield", True)  # swap in the ADS
    p.add("abyssal whip")  # the ADS evicts a 2h godsword —
    output(p.equip_item, "abyssal whip", True)  # wield a 1h like a real player
    p.add("swordfish", 28)
    str_before, def_before = p.skills["strength"], p.skills["defence"]
    random.seed(7)
    out = do(p, "fight elvarg")
    n = 0
    while p.combat is not None and p.hp > 0 and n < 400:
        if p.hp < 35 and p.has("swordfish"):
            out += do(p, "eat swordfish")
        else:
            out += do(p, "attack")
        n += 1
    assert quest_stage(p, "dragon_slayer") == "complete", (
        f"elvarg killed & quest complete: {out[-600:]}"
    )
    assert "anti-dragon shield deflects" in out or "dragonfire" not in out.lower(), (
        "dragonfire shield message seen"
    )
    assert p.skills["strength"] - str_before >= 18650, "18650 str xp"
    assert p.skills["defence"] - def_before >= 18650, "18650 def xp"

    # rewards unlocked
    p.add("rune platebody")
    out = output(p.equip_item, "rune platebody")
    assert p.equipment.get("body") == "rune platebody", f"rune platebody wearable post-quest: {out}"
    assert "crandor_saved" in earned_achievements(p), "achievement earned"


def test_the_shield_against_dragonfire():
    p = _adventurer("complete")
    p.equipment["shield"] = "anti-dragon shield"
    assert dragonfire_adjust(p, 12) == 4, "shielded fire reduced"
    p.equipment["shield"] = None
    assert dragonfire_adjust(p, 12) == 18, "unshielded fire boosted"


def test_the_stage_is_saved_and_in_the_journal():
    p = _adventurer("maps")
    data = serialize(p)
    p2 = deserialize(data)
    assert p2.quests["dragon_slayer"] == "maps", "save round-trip keeps stage"

    # journal renders
    out = output(cmd_quests, p2, "")
    assert "Quest points" in out, f"journal shows qp: {out}"
    assert "Dragon Slayer" in out, "journal lists Dragon Slayer"
