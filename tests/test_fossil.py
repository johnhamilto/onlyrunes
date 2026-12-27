"""Fossil Island / Dragon Slayer II / Vorkath: the quest chain, the Ungael
gate, dragon-bane gear, and the dragonfire ward."""

import contextlib
import io
import random

from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, QUEST_POINTS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.combat.foes import new_monster
from onlyrunes.systems.combat.formulas import dragonfire_adjust
from onlyrunes.systems.combat.player_turn import resolve_player_hit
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


def maxed(name):
    p = Player(name)
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.quests["dragon_slayer"] = "complete"  # lance req is quest-free here
    p.add("dragon hunter lance")
    p.equip_item("dragon hunter lance", silent=True)  # real damage vs dragons
    p.style = "melee"
    p.attack_type = "stab"
    p.hp = p.max_hp
    return p


def flat(s):
    return " ".join(s.split())  # collapse word-wrap for matching


def total_dmg(seed, dragon_flag):
    random.seed(seed)
    MONSTERS["rune dragon"]["dragon"] = dragon_flag
    tot = 0
    for _ in range(400):
        m = new_monster(Player(), "rune dragon")
        m["cur"] = 10**9
        with contextlib.redirect_stdout(io.StringIO()):
            resolve_player_hit(db, m)
        tot += 10**9 - m["cur"]
    return tot


def test_ds2_is_gated_behind_dragon_slayer():
    global db
    p = maxed("Novice")
    p.quests.pop("dragon_slayer", None)  # undo the helper's completion
    p.location = "fossil_island"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "not_started" and "DRAGON SLAYER" in flat(out), (
        "DS2 refused before Dragon Slayer",
        flat(out)[:200],
    )
    # --- start DS2 ---
    p.quests["dragon_slayer"] = "complete"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "relics", (
        "DS2 starts once Dragon Slayer is done",
        out[:200],
    )
    # --- metal dragons drop relics on the relic stage ---
    p.location = "lithkren_vault"
    for mon in ("mithril dragon", "adamant dragon", "rune dragon"):
        do(p, f"fight {mon}")
        n = 0
        while p.combat is not None and n < 200:
            p.hp = p.max_hp
            do(p, "attack")
            n += 1
    assert p.count("dragonkin relic") == 3, (
        "three metal dragon kills yield three relics",
        f"got {p.count('dragonkin relic')}",
    )
    # extra kills don't over-grant
    do(p, "fight mithril dragon")
    n = 0
    while p.combat is not None and n < 200:
        p.hp = p.max_hp
        do(p, "attack")
        n += 1
    assert p.count("dragonkin relic") == 3, "relics cap at three"
    # --- hand in relics -> galvek stage ---
    p.location = "fossil_island"
    out = do(p, "talk")
    assert quest_stage(p, "dragon_slayer_2") == "galvek" and p.count("dragonkin relic") == 0, (
        "relics advance the quest to galvek",
        out[:200],
    )
    # --- Galvek only appears on the shore during the galvek stage ---
    assert "galvek" in room_monsters(p, "ungael_shore"), (
        "galvek breaches at ungael during the quest"
    )
    tourist = maxed("Tourist")
    assert "galvek" not in room_monsters(tourist, "ungael_shore"), "galvek hidden from non-questers"
    # --- Vorkath's crater is sealed until DS2 is complete ---
    p.location = "ungael_shore"
    out = do(p, "go crater")
    assert p.location == "ungael_shore" and "DRAGON SLAYER II" in flat(out), (
        "crater sealed before DS2 complete",
        flat(out)[:200],
    )
    # --- kill Galvek -> quest complete + lance reward ---
    p.location = "ungael_shore"
    do(p, "fight galvek")
    n = 0
    while p.combat is not None and n < 300:
        p.hp = p.max_hp
        do(p, "attack")
        n += 1
    assert quest_stage(p, "dragon_slayer_2") == "complete", (
        "Galvek falls and completes DS2",
        quest_stage(p, "dragon_slayer_2"),
    )
    assert p.has("dragon hunter lance"), "DS2 awards the dragon hunter lance"
    assert QUEST_POINTS["dragon_slayer_2"] == 5, "DS2 is worth 5 QP"
    check_achievements(p)
    assert "dragonkin_bane" in getattr(p, "achievements", []), "Dragonkin's Bane achievement"
    # --- crater opens; Vorkath is fightable ---
    out = do(p, "go crater")
    assert p.location == "vorkath_crater", ("crater opens after DS2", out[:150])
    p.hp = p.max_hp
    do(p, "fight vorkath")
    assert p.combat is not None and MONSTERS["vorkath"].get("boss"), "Vorkath is a boss fight"
    saw_spawn = False
    n = 0
    while p.combat is not None and n < 400:
        p.hp = p.max_hp
        out = do(p, "attack")
        if "ZOMBIFIED SPAWN" in out:
            saw_spawn = True
        n += 1
    assert "vorkath" in getattr(p, "bosses", []), "Vorkath slain"
    assert saw_spawn, "the zombified spawn mechanic fired"
    check_achievements(p)
    assert "vorkath" in getattr(p, "achievements", []), "Vorkath achievement"
    db = maxed("Baner")
    db.add("dragon hunter lance")
    db.equip_item("dragon hunter lance", silent=True)
    db.style = "melee"
    db.attack_type = "stab"
    with_bane = total_dmg(3, True)
    without = total_dmg(3, False)
    MONSTERS["rune dragon"]["dragon"] = True  # restore
    assert with_bane > without, (
        "dragon-bane boosts damage vs dragons",
        f"{with_bane} vs {without}",
    )


def test_dragonfire_ward_soaks_flames():
    w = maxed("Warded")
    w.equipment["shield"] = "dragonfire ward"
    with contextlib.redirect_stdout(io.StringIO()):
        soaked = dragonfire_adjust(w, 30)
    w.equipment["shield"] = None
    with contextlib.redirect_stdout(io.StringIO()):
        raw = dragonfire_adjust(w, 30)
    assert soaked == 10 and raw == 45, (
        "dragonfire ward soaks flames like the anti-dragon shield",
        f"soaked {soaked}, raw {raw}",
    )


def test_gear_requirements():
    low = Player("Weak")
    low.members = True
    low.add("dragon hunter lance")
    out = do(low, "equip dragon hunter lance")
    assert low.equipment.get("weapon") != "dragon hunter lance" and "attack level 78" in out, (
        "lance needs attack 78",
        out[:120],
    )


def test_travel_hub_region():
    assert TRAVEL_HUBS.get("fossil island") == "fossil_island", "fossil island is a travel hub"
    assert ROOMS["port_phasmatys"]["exits"].get("fossil") == "fossil_island", (
        "phasmatys sails to fossil island"
    )
