"""The Theatre of Blood: the Maiden, Xarpus and Verzik, one act after the other."""

from __future__ import annotations

from helpers import do, flat, kill, kitted, swordsman

from onlyrunes.core.tables import ITEMS, ROOMS
from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.records.achievements import check_achievements


def test_the_three_acts():
    h = swordsman("scythe of vitur", "slash")
    h.location = "port_phasmatys"
    do(h, "go coast")
    assert h.location == "ver_sinhaza", "Ver Sinhaza reachable east of Phasmatys"

    # the theatre is sealed until the Lady lets you in
    out = do(h, "go theatre")
    assert h.location == "ver_sinhaza" and "Theatre" in flat(out), (
        f"theatre sealed before the quest: {flat(out)[:160]}"
    )

    out = do(h, "talk")
    assert quest_stage(h, "theatre_of_blood") == "maiden", f"the Lady starts the raid: {out[:200]}"

    # only Act I's boss is present to start
    assert "the maiden" in room_monsters(h, "tob_maiden") and "verzik vitur" not in room_monsters(
        h, "tob_verzik"
    ), "only the Maiden is on stage now"

    do(h, "go theatre")
    assert h.location == "tob_maiden", "the theatre admits the raider"

    # Act I -> II -> Finale, each kill advancing the stage and the room
    won = kill(h, "the maiden")
    assert won and quest_stage(h, "theatre_of_blood") == "xarpus" and h.location == "tob_xarpus", (
        "Maiden falls -> Act II (Xarpus), auto-advanced"
    )
    won = kill(h, "xarpus")
    assert won and quest_stage(h, "theatre_of_blood") == "verzik" and h.location == "tob_verzik", (
        "Xarpus falls -> Finale (Verzik), auto-advanced"
    )
    at0 = h.skills["attack"]
    won = kill(h, "verzik vitur")
    assert won and quest_stage(h, "theatre_of_blood") == "complete", (
        "Verzik falls, the Theatre is complete"
    )
    assert h.has("scythe of vitur") and h.skills["attack"] - at0 >= 40000, (
        "scythe of vitur + big xp granted"
    )
    assert h.location == "ver_sinhaza", "swept back to the lobby after the show"
    check_achievements(h)
    assert "final_boss" in h.achievements, "The Final Boss achievement"

    # the theatre is replayable: talking again re-arms Act I
    out = do(h, "talk")
    assert "always" in out.lower() or "show" in out.lower(), (
        f"theatre replayable after completion (Lady welcomes back): {out[:160]}"
    )


def test_no_stage_traps_you():
    for room in ("tob_maiden", "tob_xarpus", "tob_verzik"):
        assert bool(ROOMS[room]["exits"]), f"{room} has an exit (no soft-lock)"


def _best(stat, fits):
    """The item with the most of a stat among those that fit."""
    worn = {i: d["equip"] for i, d in ITEMS.items() if d.get("equip")}
    return max((i for i in worn if fits(worn[i])), key=lambda i: worn[i].get(stat, 0))


def test_its_gear_is_the_best():
    assert _best("aslash", lambda e: e.get("two_handed")) == "scythe of vitur", (
        "scythe of vitur is slash BIS (2h)"
    )
    assert _best("dstab", lambda e: e["slot"] == "body") == "torva platebody", (
        "torva platebody is body BIS"
    )


def test_the_scythe_can_be_wielded():
    g = kitted()
    g.add("scythe of vitur")
    out = do(g, "equip scythe of vitur")
    assert g.equipment.get("weapon") == "scythe of vitur", f"scythe equips at 80/80: {out[:120]}"
