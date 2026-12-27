"""World-state purity: quest-story monsters are a per-player view
(QUEST_SPAWNS overlay) and the shared ROOMS map is never mutated per
player. This is the invariant that keeps saves honest today and the
engine ready for many players in one world tomorrow."""

import contextlib
import io
import json

from onlyrunes.content.desert.desert_treasure import _DT_GUARDIANS
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, QUEST_SPAWNS, ROOMS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.web.api import player_from_json, player_to_json


def do(p, cmd):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, cmd)
    return buf.getvalue()


def test_worldstate():
    MANOR_BASE = list(ROOMS["draynor_manor"]["monsters"])
    # --- two players, one world, different stories ---
    slayer = Player("VanHelsing")
    tourist = Player("Tourist")
    for s in ("attack", "strength", "defence", "hitpoints"):
        slayer.skills[s] = XP_TABLE[70]
    slayer.hp = slayer.max_hp
    slayer.location = "draynor_village"
    out = do(slayer, "talk morgan")
    assert slayer.quests.get("vampyre_slayer") == "started", ("quest started", out)
    assert ROOMS["draynor_manor"]["monsters"] == MANOR_BASE, (
        "world map NOT mutated by quest start",
        str(ROOMS["draynor_manor"]["monsters"]),
    )
    assert "count draynor" in room_monsters(slayer, "draynor_manor"), "slayer sees the count"
    assert "count draynor" not in room_monsters(tourist, "draynor_manor"), (
        "tourist does NOT see the count"
    )
    # the count is visible in look and fightable
    slayer.location = "draynor_manor"
    out = do(slayer, "look")
    assert "count draynor" in out, ("look lists the count for the quester", out[-300:])
    tourist.location = "draynor_manor"
    out = do(tourist, "look")
    assert "count draynor" not in out, ("look hides the count from the tourist", out[-300:])
    out = do(tourist, "fight count draynor")
    assert tourist.combat is None, ("tourist can't fight the count", out[:200])
    out = do(slayer, "fight count draynor")
    assert slayer.combat is not None, ("quester can fight the count", out[:200])
    guard = 0
    while slayer.combat is not None and guard < 200:
        do(slayer, "attack")
        guard += 1
        if slayer.hp < slayer.max_hp * 0.3:
            slayer.hp = slayer.max_hp  # keep the demo on rails
    assert slayer.quests.get("vampyre_slayer") == "complete", "count slain, quest complete"
    assert "count draynor" not in room_monsters(slayer, "draynor_manor"), (
        "count gone after the kill (predicate flip)"
    )
    assert ROOMS["draynor_manor"]["monsters"] == MANOR_BASE, "world map still pristine after kill"


def test_save_load_needs_no_respawn_bookkeeping():
    mid = Player("Midquest")
    mid.quests["priest_in_peril"] = "guardian"
    data = player_to_json(mid)
    back = player_from_json(data)
    assert json.loads(data).get("v") == 1, "save stamps a format version"
    assert "temple guardian" in room_monsters(back, "paterdomus"), (
        "mid-quest monster visible after load, no respawn code"
    )
    assert "temple guardian" not in ROOMS["paterdomus"]["monsters"], (
        "paterdomus map untouched by the load"
    )


def test_dt_guardians_alive_while_the_diamond_is_unclaimed():
    dt = Player("Raider")
    dt.members = True
    dt.quests["desert_treasure"] = "diamonds"
    gem, room, _s = _DT_GUARDIANS["kamil"]
    assert "kamil" in room_monsters(dt, room), "DT guardian up while gem unclaimed"
    dt.add(gem)
    assert "kamil" not in room_monsters(dt, room), "DT guardian gone once gem is held"
    dt.take(gem)
    assert "kamil" in room_monsters(dt, room), "dropping the gem wakes the guardian again"


def test_the_whole_map_holds_no_player_conjured_monsters_at_rest():
    strays = [(rm, m) for rm, m, _fn in QUEST_SPAWNS if m in ROOMS[rm].get("monsters", [])]
    assert not strays, ("no quest-story monster baked into the static map", str(strays))
    # every QUEST_SPAWNS entry names a real room + a real monster, and the
    # roster covers the known quest-story spawns (grows as content is added)
    bad_spawns = [(rm, m) for rm, m, _f in QUEST_SPAWNS if rm not in ROOMS or m not in MONSTERS]
    assert not bad_spawns, ("every QUEST_SPAWNS entry is a real room+monster", str(bad_spawns))
    spawn_mons = {m for _r, m, _f in QUEST_SPAWNS}
    assert {
        "count draynor",
        "temple guardian",
        "the draugen",
        "the experiment",
        "galvek",
    } <= spawn_mons and len(QUEST_SPAWNS) >= 9, (
        "QUEST_SPAWNS covers the quest-story monsters",
        str(sorted(spawn_mons)),
    )
