"""Zulrah: the rotating forms, live weakness swaps, venom pressure, the
toxic arsenal (blowpipe self-ammo, serpentine immunity, swamp trident)."""

import contextlib
import io
import random

from onlyrunes.content.tirannwn.zulrah import _zulrah_poison
from onlyrunes.core.player import Player
from onlyrunes.core.tables import BOSS_TURN, ITEMS, MONSTERS, REGIONS, ROOMS, TRAVEL_HUBS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.status import tick_poison
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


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
    if style == "ranged" and p.equipment.get("ammo"):
        p.add(p.equipment["ammo"], 20000)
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
    p.add("shark", 1000)
    return p


def test_zulrah():
    for rm in ("zul_andra", "zulrah_shrine"):
        assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    assert ROOMS["shilo_village"]["exits"].get("river") == "zul_andra", "shilo river boat"
    assert TRAVEL_HUBS.get("zul-andra") == "zul_andra", "zul-andra travel hub"
    mon = dict(MONSTERS["zulrah"])
    mon["name"] = "zulrah"
    mon["cur"] = mon["hp"]
    pz = fresh_max()
    pz.active_prayers = []
    forms = []
    for _ in range(9):
        pz.hp = pz.max_hp
        out = run(BOSS_TURN["zulrah"], pz, mon)
        if "GREEN" in out:
            forms.append(("green", dict(mon["dbonus"])))
        elif "CRIMSON" in out:
            forms.append(("red", dict(mon["dbonus"])))
        elif "BLUE" in out:
            forms.append(("blue", dict(mon["dbonus"])))
    assert [f[0] for f in forms] == ["green", "red", "blue"], (
        "three forms in nine turns",
        str([f[0] for f in forms]),
    )
    assert forms[0][1]["magic"] == 10 and forms[0][1]["slash"] == 120, "green opens to magic"
    assert forms[1][1]["slash"] == 10 and forms[1][1]["magic"] == 120, "red opens to steel"
    assert forms[2][1]["ranged"] == 10 and forms[2][1]["magic"] == 120, "blue opens to arrows"
    orig_r = random.random
    random.random = lambda: 0.1
    pv = fresh_max()
    pv.poison = 0
    run(_zulrah_poison, pv, mon, 5)
    random.random = orig_r
    assert pv.poison > 0, "zulrah envenoms"
    pv.add("serpentine helm")
    run(pv.equip_item, "serpentine helm", True)
    out = run(tick_poison, pv)
    assert pv.poison == 0 and "harmlessly" in out, ("serpentine helm drinks the venom", out)
    pb = fresh_max("ranged")
    pb.add("toxic blowpipe")
    run(pb.equip_item, "toxic blowpipe", True)
    pb.equipment["ammo"] = None  # no ammo at all
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    atk = player_attack(pb, dummy)
    assert atk is not None and atk[0] == "ranged", ("blowpipe shoots without ammo", str(atk))
    pc = fresh_max()
    pc.add("tanzanite fang")
    pc.add("needle")
    pc.add("thread", 5)
    out = run(cmd_craft, pc, "toxic blowpipe")
    assert pc.has("toxic blowpipe"), ("fang fletches the blowpipe", out)
    pc.add("serpentine visage")
    out = run(cmd_craft, pc, "serpentine helm")
    assert pc.has("serpentine helm"), ("visage crafts the helm", out)
    pc.add("magic fang")
    out = run(cmd_craft, pc, "trident of the swamp")
    assert not pc.has("trident of the swamp"), ("swamp trident needs the sea trident too", out)
    pc.add("trident of the seas")
    out = run(cmd_craft, pc, "trident of the swamp")
    assert pc.has("trident of the swamp") and not pc.has("trident of the seas"), (
        "fang + trident forge the swamp trident",
        out,
    )
    assert ITEMS["trident of the swamp"]["equip"]["powered"] == 25, (
        "swamp trident is the stronger staff"
    )
    pk = fresh_max("magic")
    pk.add("trident of the swamp")
    run(pk.equip_item, "trident of the swamp", True)
    pk.add("serpentine helm")
    run(pk.equip_item, "serpentine helm", True)
    pk.add("antipoison", 10)
    pk.location = "zulrah_shrine"
    run(dispatch, pk, "fight zulrah")
    n = 0
    while pk.combat is not None and pk.hp > 0 and n < 600:
        n += 1
        pk.prayer_points = pk.prayer_max()
        if pk.hp < 65 and pk.has("shark"):
            run(dispatch, pk, "eat shark")
            continue
        run(dispatch, pk, "attack")
    won = pk.hp > 0 and pk.combat is None
    assert won, ("zulrah slain by the swamp trident", f"turns={n}")
    assert "snake_charmer" in earned_achievements(pk), "snake charmer achievement"
    seen = set()
    pd = fresh_max()
    for _ in range(500):
        out = run(_roll_drops, pd, MONSTERS["zulrah"])
        for f in ("tanzanite fang", "magic fang", "serpentine visage"):
            if f in out:
                seen.add(f)
    assert len(seen) == 3, ("all three uniques drop", str(seen))
    ps = fresh_max()
    ps.add("toxic blowpipe")
    ps.bosses = ["zulrah"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.has("toxic blowpipe") and "zulrah" in ps2.bosses, "blowpipe + boss survive"
