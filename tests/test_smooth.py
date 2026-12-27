"""The smoothness batch: goto auto-walk, Enter-repeat, autoeat,
bare chop/mine best-tier, travel auto-rest, gear <style>."""

import contextlib
import io
import json

from onlyrunes.core.player import Player
from onlyrunes.core.tables import ITEMS, ROCKS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.web.api import player_from_json, player_to_json


def do(p, cmd):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(p, cmd)
    return buf.getvalue()


def test_enter_repeats_the_last_command():
    p = Player("Repeater")
    do(p, "stats")
    out = do(p, "")
    assert "(again: stats)" in out, ("Enter repeats the last command", out[:200])
    assert "attack" in out.lower(), ("repeat actually ran it", out[:300])
    p2 = Player("Silent")
    out = do(p2, "")
    assert out.strip() == "", ("Enter with no history does nothing", out[:120])
    out = do(p, "zzzznonsense")
    out = do(p, "")
    assert "(again: stats)" in out, ("typos are not remembered for repeat", out[:200])


def test_enter_re_fights_after_a_kill():
    p3 = Player("Grinder")
    for s in ("attack", "strength", "defence", "hitpoints"):
        p3.skills[s] = XP_TABLE[60]
    p3.hp = p3.max_hp
    p3.location = "cow_field"
    out = do(p3, "fight cow")
    guard = 0
    while p3.combat is not None and guard < 60:
        do(p3, "attack")
        guard += 1
    assert p3.combat is None, "fight ended"
    out = do(p3, "")
    assert "(again: fight cow)" in out and p3.combat is not None, (
        "Enter after a kill re-fights",
        out[:200],
    )
    while p3.combat is not None and guard < 120:
        do(p3, "attack")
        guard += 1


def test_goto_auto_walk_through_discovered_rooms():
    p4 = Player("Walker")
    do(p4, "look")
    do(p4, "go west")  # castle -> cow field (discovers it)
    assert p4.location == "cow_field", "walked to the cow field"
    if p4.combat:
        do(p4, "flee")
        do(p4, "flee")
        do(p4, "flee")
    do(p4, "go east")
    if p4.combat:
        do(p4, "flee")
        do(p4, "flee")
        do(p4, "flee")
    p4.combat = None
    p4.hp = p4.max_hp
    out = do(p4, "goto cow field")
    assert "You walk:" in out and (p4.location == "cow_field" or p4.combat is not None), (
        "goto walks to a discovered room",
        out[:300],
    )
    p4.combat = None
    p4.location = "cow_field"
    out = do(p4, "goto bank")  # nearest discovered bank (the castle)
    assert p4.combat is not None or ROOMS[p4.location].get("bank"), (
        "goto bank finds the nearest bank",
        out[:300],
    )
    p4.combat = None
    out = do(p4, "goto varrock square")  # exists, but undiscovered
    assert "haven't found the way" in out, ("goto refuses undiscovered places", out[:200])
    out = do(p4, "goto xyzzyplace")
    assert "don't know a place" in out, ("goto handles nonsense kindly", out[:200])
    out = do(p4, "go bank")  # 'go <place>' falls through to goto
    assert "right here" in out or "You walk:" in out, ("'go bank' auto-walks too", out[:200])
    out = do(p4, "go north")  # cow field has no north exit
    assert "can't go that way" in out or p4.location != "cow_field", (
        "'go <compass>' still refuses cleanly",
        out[:200],
    )


def test_autoeat():
    p5 = Player("Nibbler")
    for s in ("attack", "strength", "defence", "hitpoints"):
        p5.skills[s] = XP_TABLE[40]
    p5.hp = p5.max_hp
    p5.inventory = {"swordfish": 5, "coins": 100}
    p5.location = "cow_field"
    do(p5, "fight cow")
    assert p5.combat is not None, "in combat for autoeat test"
    fish0 = p5.count("swordfish")
    p5.hp = max(2, int(p5.max_hp * 0.2))  # badly hurt
    out = do(p5, "attack")
    if p5.combat is None:  # cow died first — restart once
        do(p5, "fight cow")
        p5.hp = max(2, int(p5.max_hp * 0.2))
        out = do(p5, "attack")
    assert "autoeat" in out and p5.count("swordfish") < fish0, (
        "autoeat kicks in when badly hurt",
        out[-300:],
    )
    assert p5.hp > p5.max_hp * 0.2 or p5.combat is None, "autoeat healed"
    out = do(p5, "autoeat off")
    assert "OFF" in out, ("autoeat toggles off in combat", out[:200])
    p5.hp = max(2, int(p5.max_hp * 0.2))
    fish1 = p5.count("swordfish")
    out = do(p5, "attack")
    assert "autoeat:" not in out and p5.count("swordfish") == fish1, (
        "no reflex eating when off",
        out[-200:],
    )
    p5.combat = None
    out = do(p5, "autoeat on")
    assert "ON" in out, ("autoeat toggles back on", out[:200])


def test_bare_chop_mine_pick_the_best_tier_you_can_do():
    p6 = Player("Lumber")
    p6.skills["woodcutting"] = XP_TABLE[30]
    oak_room = next(
        r for r, d in ROOMS.items() if "oak" in d.get("trees", []) and "tree" in d.get("trees", [])
    )
    p6.location = oak_room
    out = do(p6, "chop")
    assert "oak" in out, ("bare 'chop' picks the best tree (oak)", out[:250])
    p7 = Player("Digger")
    p7.skills["mining"] = XP_TABLE[30]
    iron_room = next(
        r
        for r, d in ROOMS.items()
        if "iron" in d.get("rocks", []) and "copper" in d.get("rocks", [])
    )
    p7.location = iron_room
    rocks_here = ROOMS[iron_room]["rocks"]
    expect = max((x for x in rocks_here if ROCKS[x][1] <= 30), key=lambda x: ROCKS[x][1])
    out = do(p7, "mine")
    assert expect in out, (f"bare 'mine' picks the best rock ({expect})", out[:250])
    # --- travel without energy ---
    p8 = Player("Roadie")
    p8.location = "lumbridge_castle"
    p8.run_energy = 0
    out = do(p8, "travel varrock")
    assert "on foot" in out and p8.location == TRAVEL_HUBS["varrock"], (
        "travel without energy goes on foot",
        out[:300],
    )
    p8.combat = None
    # --- gear <style> ---
    p9 = Player("Fashion")
    p9.skills["magic"] = XP_TABLE[45]
    p9.skills["ranged"] = XP_TABLE[45]
    p9.skills["defence"] = XP_TABLE[45]  # mystic/d'hide demand defence
    p9.quests["dragon_slayer"] = "complete"  # d'hide body is quest-locked
    p9.members = True
    for it in (
        "mystic robe top",
        "mystic robe bottom",
        "staff of fire",
        "maple shortbow",
        "green d'hide body",
        "iron arrow",
    ):
        if it in ITEMS:
            p9.add(it, 50 if it == "iron arrow" else 1)
    out = do(p9, "gear magic")
    assert p9.style == "magic", ("gear magic switches style", out[:300])
    assert p9.equipment.get("body") == "mystic robe top" or "mystic" in (
        p9.equipment.get("body") or ""
    ), ("gear magic wears the robes", str(p9.equipment))
    out = do(p9, "gear ranged")
    assert p9.style == "ranged", ("gear ranged switches back", out[:200])
    assert "bow" in (p9.equipment.get("weapon") or ""), (
        "gear ranged equips d'hide/bow",
        str(p9.equipment),
    )
    out = do(p9, "gear")
    assert "ranged" in out, ("bare 'gear' re-checks current style", out[:200])
    out = do(p9, "gear cabbage")
    assert "melee" in out and "magic" in out, ("gear rejects nonsense styles", out[:200])
    # --- seen/autoeat survive the save ---
    p10 = Player("Saver")
    do(p10, "go west")
    p10.combat = None
    p10.autoeat = False
    data = player_to_json(p10)
    q = player_from_json(data)
    assert "cow_field" in getattr(q, "seen", set()), (
        "discovered rooms survive the save",
        str(getattr(q, "seen", None)),
    )
    assert q.autoeat is False, "autoeat setting survives the save"
    old = json.loads(data)
    del old["seen"]
    old["members"] = False
    q2 = player_from_json(json.dumps(old))
    assert TRAVEL_HUBS["varrock"] in q2.seen and TRAVEL_HUBS["lumbridge"] in q2.seen, (
        "old saves seed free travel hubs",
        str(sorted(q2.seen))[:200],
    )
    members_hub = next((r for r in set(TRAVEL_HUBS.values()) if ROOMS[r].get("members")), None)
    if members_hub:
        assert members_hub not in q2.seen, ("old f2p saves don't learn members cities", members_hub)
