"""Desert deep: Sophanem wiring, Pyramid Plunder, Desert Treasure e2e,
the four guardians, and the Ancient Magicks spellbook with its on-hit
effects."""

import contextlib
import io
import random

from onlyrunes.content.desert.desert_treasure import _DT_GUARDIANS
from onlyrunes.content.desert.pyramid_plunder import cmd_plunder
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.equipment import cmd_autocast
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.quests.journal import cmd_quests, quest_points, quest_stage
from onlyrunes.systems.quests.spawns import room_monsters
from onlyrunes.systems.world.walking import cmd_go
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def do(p, cmd):
    return run(dispatch, p, cmd)


def settle(pl):
    guard = 0
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 400:
        guard += 1
        run(dispatch, pl, "attack")


def fresh_max(style="melee"):
    p = Player("T")
    p.members = True
    for s in SKILLS:
        p.skills[s] = XP_TABLE[99]
    p.hp = p.max_hp
    p.prayer_points = p.prayer_max()
    for slot, item in best_gear_for_style(style).items():
        p.add(item)
        run(p.equip_item, item, True)
    if style == "magic":
        for r in (
            "air rune",
            "water rune",
            "earth rune",
            "fire rune",
            "blood rune",
            "death rune",
            "chaos rune",
            "mind rune",
        ):
            p.add(r, 5000)
    run(
        dispatch,
        p,
        {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}[style],
    )
    p.add("shark", 800)
    return p


def fight(p, mname, style_pray=None, max_turns=600):
    run(dispatch, p, f"fight {mname}")
    n = 0
    while p.combat is not None and p.hp > 0 and n < max_turns:
        n += 1
        if p.prayer_points < 12:
            p.prayer_points = p.prayer_max()
        if style_pray and not p.prayer_protects(style_pray):
            nm = {"ranged": "missiles"}.get(style_pray, style_pray)
            run(dispatch, p, f"pray protect from {nm}")
            continue
        if p.hp < 60 and p.has("shark"):
            run(dispatch, p, "eat shark")
            continue
        run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n


def test_ancients():
    for rm in ("sophanem", "plunder_pyramid", "jaldraocht"):
        assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    assert ROOMS["nardah"]["exits"].get("south") == "sophanem", "nardah road south"
    assert ROOMS["sophanem"].get("desert") is True, "sophanem is desert (heat applies)"
    lo = Player("Butterfingers")
    lo.members = True
    lo.location = "plunder_pyramid"
    out = run(cmd_plunder, lo, "")
    assert "21" in out, ("thieving 1 refused", out)
    pp = fresh_max()
    pp.location = "plunder_pyramid"
    xp0 = pp.skills["thieving"]
    c0 = pp.count("coins")
    tiers = []
    for _ in range(8):
        out = run(cmd_plunder, pp, "")
        for t in range(1, 9):
            if f"Room {t} of 8" in out:
                tiers.append(t)
    assert tiers == list(range(1, 9)), ("eight rooms, deeper each time", str(tiers))
    assert pp.count("coins") > c0, "plunder pays"
    assert pp.skills["thieving"] > xp0, "thieving xp flows"
    out = do(pp, "plunder 5")
    assert "thieving xp" in out and "actions" in out, ("plunder batches", out[-200:])
    # the sceptre, eventually (force the odds)
    orig_r = random.random
    random.random = lambda: 0.01
    pp.plunder_tier = 7
    run(cmd_plunder, pp, "")
    random.random = orig_r
    assert pp.has("pharaoh's sceptre"), "the sceptre waits in room 8"
    # leaving resets the depth
    run(cmd_go, pp, "out")
    run(cmd_go, pp, "pyramid")
    out = run(cmd_plunder, pp, "")
    assert "Room 1 of 8" in out, ("leaving resets to room 1", out)
    p = fresh_max()
    p.quests.pop("desert_treasure", None)
    p.location = "jaldraocht"
    out = run(dispatch, p, "pray altar")
    assert "Archaeologist" in out or "Desert Treasure" in out, ("altar inert pre-quest", out)
    p.location = "sophanem"
    out = do(p, "talk")
    assert quest_stage(p, "desert_treasure") == "diamonds", ("archaeologist starts the hunt", out)
    for g, (gem, room, _s) in _DT_GUARDIANS.items():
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
        won, _ = fight(p, g, style_pray="magic")
        assert won and p.has(gem) and g not in room_monsters(p, room), f"{g} slain, {gem} taken"
        p.hp = p.max_hp
    p.location = "sophanem"
    out = do(p, "talk")
    assert quest_stage(p, "desert_treasure") == "pyramid", ("four diamonds move the quest", out)
    qp0 = quest_points(p)
    p.location = "jaldraocht"
    out = run(dispatch, p, "pray altar")
    assert quest_stage(p, "desert_treasure") == "complete" and p.spellbook == "ancient", (
        "the altar unlocks the ancients",
        out,
    )
    assert quest_points(p) == qp0 + 3, "+3 QP"
    assert not any(
        p.has(g) for g in ("smoke diamond", "ice diamond", "blood diamond", "shadow diamond")
    ), "diamonds consumed"
    out = run(cmd_autocast, p, "ice blitz")
    assert p.autocast == "ice blitz", ("ice blitz castable on ancients", out)
    out = run(dispatch, p, "pray altar")
    assert p.spellbook == "standard", ("altar swaps back to standard", out)
    out = run(cmd_autocast, p, "ice blitz")
    assert p.autocast != "ice blitz" or "ancient" in out, (
        "standard book refuses ancient spells",
        out,
    )
    run(dispatch, p, "pray altar")
    assert p.spellbook == "ancient", "and swaps forward again"
    # a fresh character can't touch the book
    q = fresh_max("magic")
    out = run(cmd_autocast, q, "blood blitz")
    assert "ancient" in out.lower(), ("no quest, no ancients", out)
    mon = dict(MONSTERS["troll general"])
    mon["name"] = "troll general"
    mon["cur"] = mon["hp"]
    pz = fresh_max("magic")
    pz.quests["desert_treasure"] = "complete"
    pz.spellbook = "ancient"
    run(cmd_autocast, pz, "ice blitz")
    orig_r = random.random
    random.random = lambda: 0.01  # always hit, always proc
    out = run(resolve_player_hit, pz, mon)
    random.random = orig_r
    assert mon.get("stunned") is True, ("ice blitz freezes", out)
    mon.pop("stunned", None)
    run(cmd_autocast, pz, "blood blitz")
    pz.hp = 50
    random.random = lambda: 0.01
    out = run(resolve_player_hit, pz, mon)
    random.random = orig_r
    assert pz.hp > 50, ("blood blitz heals", out)
    run(cmd_autocast, pz, "shadow blitz")
    att0 = mon["attack"]
    random.random = lambda: 0.01
    out = run(resolve_player_hit, pz, mon)
    random.random = orig_r
    assert mon["attack"] <= att0 - 3, ("shadow blitz saps attack", out)
    run(cmd_autocast, pz, "smoke blitz")
    mon["cur"] = mon["hp"]
    random.random = lambda: 0.01
    out = run(resolve_player_hit, pz, mon)
    random.random = orig_r
    assert "chokes" in out, ("smoke blitz chokes for extra", out)
    # an ancient kill, end to end
    pk = fresh_max("magic")
    pk.quests["desert_treasure"] = "complete"
    pk.spellbook = "ancient"
    run(cmd_autocast, pk, "ice blitz")
    pk.location = "vetion_rift"
    won, tv = fight(pk, "vet'ion", style_pray="melee")
    assert won, ("vet'ion falls to ice blitz", f"turns={tv}")
    ps = fresh_max()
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
    j = Player("J")
    out = run(cmd_quests, j, "")
    assert "Desert Treasure" in out and "start: the Archaeologist" in out, (
        "journal lists desert treasure"
    )
