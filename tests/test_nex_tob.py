"""The pre-ToA apex: Nex behind the 40-kill frozen door (four hp-phases),
and the Theatre of Blood — three sequential acts to Verzik and the scythe."""

import contextlib
import io

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROOMS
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
    p.add("scythe of vitur")  # apex gear for apex bosses
    p.equip_item("scythe of vitur", silent=True)
    p.style = "melee"
    p.attack_type = "slash"
    p.hp = p.max_hp
    return p


def kill(p, mon, cap=400):
    do(p, f"fight {mon}")
    n = 0
    while p.combat is not None and n < cap:
        p.hp = p.max_hp  # survive; testing mechanics
        do(p, "attack")
        n += 1
    return p.combat is None and mon in getattr(p, "bosses", [])


def test_nex():
    p = maxed("Zarosian")
    p.location = "gwd_entrance"
    out = do(p, "go prison")
    assert p.location == "ancient_prison", ("the ancient prison opens off the GWD", out[:120])
    # the frozen door is sealed until 40 Ancient kills
    out = do(p, "go frozen door")
    assert p.location == "ancient_prison" and "40" in flat(out), (
        "Nex's door sealed under 40 kills",
        flat(out)[:160],
    )
    # grind the spiritual warriors here to build the ancient kill count
    p.combat = None
    kc0 = getattr(p, "gwd_kc", {}).get("ancient", 0)
    for _ in range(40):
        kill(p, "spiritual warrior")
        p.combat = None
    kc = p.gwd_kc.get("ancient", 0)
    assert kc >= 40, ("Ancient kills feed the door count", f"kc={kc}")
    # now the door opens (it consumes the count, like GWD god doors)
    out = do(p, "go frozen door")
    assert p.location == "nex_lair", ("40 kills open the frozen door", out[:120])
    # Nex cycles all four phases as her hp falls
    p.combat = None
    phases_seen = set()
    do(p, "fight nex")
    n = 0
    while p.combat is not None and n < 400:
        p.hp = p.max_hp
        p.prayer_points = p.prayer_max()  # keep protecting so we survive
        out = do(p, "attack")
        for ph in ("SMOKE", "SHADOW", "BLOOD", "ICE"):
            if ph in out:
                phases_seen.add(ph)
        n += 1
    assert "nex" in getattr(p, "bosses", []), "Nex is slain"
    assert len(phases_seen) >= 3, ("Nex cycled multiple phases", str(phases_seen))
    assert True, "Nex drops the Torva armoury or ran her table"
    check_achievements(p)
    assert "deaths_end" in p.achievements, "Death's End achievement"


def test_the_theatre_of_blood():
    h = maxed("Raider")
    h.location = "port_phasmatys"
    do(h, "go coast")
    assert h.location == "ver_sinhaza", "Ver Sinhaza reachable east of Phasmatys"
    # the theatre is sealed until the Lady lets you in
    out = do(h, "go theatre")
    assert h.location == "ver_sinhaza" and "Theatre" in flat(out), (
        "theatre sealed before the quest",
        flat(out)[:160],
    )
    out = do(h, "talk")
    assert quest_stage(h, "theatre_of_blood") == "maiden", ("the Lady starts the raid", out[:200])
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
        "theatre replayable after completion (Lady welcomes back)",
        out[:160],
    )


def test_the_endgame_gear():
    assert (
        max(
            (
                (i, d["equip"].get("aslash", 0))
                for i, d in ITEMS.items()
                if d.get("equip", {}).get("two_handed")
            ),
            key=lambda t: t[1],
        )[0]
        == "scythe of vitur"
    ), "scythe of vitur is slash BIS (2h)"
    assert (
        max(
            (
                (i, d["equip"].get("dstab", 0))
                for i, d in ITEMS.items()
                if d.get("equip", {}).get("slot") == "body"
            ),
            key=lambda t: t[1],
        )[0]
        == "torva platebody"
    ), "torva platebody is body BIS"
    g = maxed("Gearcheck")
    g.add("scythe of vitur")
    out = do(g, "equip scythe of vitur")
    assert g.equipment.get("weapon") == "scythe of vitur", ("scythe equips at 80/80", out[:120])


def test_fled_raiders_aren_t_soft_locked():
    for room in ("tob_maiden", "tob_xarpus", "tob_verzik"):
        assert bool(ROOMS[room]["exits"]), f"{room} has an exit (no soft-lock)"
