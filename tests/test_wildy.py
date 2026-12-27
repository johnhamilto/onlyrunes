"""Wilderness warlords: the trio (incl. Vet'ion's rebirth), Scorpia,
the Chaos Elemental's disrobe, Kolodion's magic-only arena, and the
Corporeal Beast's spear rule."""

import contextlib
import io
import random

from onlyrunes.content.morytania.fenkenstrain import cmd_bless
from onlyrunes.content.wilderness.warlords import _chaos_disrobe
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.systems.skills.tools import gather_chance
from onlyrunes.web.api import player_from_json, player_to_json


def run(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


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
        if p.hp < 62 and p.has("shark"):
            run(dispatch, p, "eat shark")
            continue
        run(dispatch, p, "attack")
    return (p.hp > 0 and p.combat is None), n


def spy(level, req):
    recorded.append(level)
    return orig(level, req)


def test_wildy():
    global orig, recorded
    for rm in (
        "wilderness_wastes",
        "callisto_den",
        "venenatis_lair",
        "vetion_rift",
        "scorpia_pit",
        "chaos_ele_lair",
        "mage_arena",
        "corp_cave",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Wilderness", f"{rm} in Wilderness"
    assert ROOMS["deep_wilderness"]["exits"].get("wastes") == "wilderness_wastes", (
        "deep wilderness opens west"
    )
    assert "wastes" in ROOMS["deep_wilderness"]["desc"], "polish kept the wastes keyword"
    p = fresh_max()
    run(dispatch, p, "style stab")  # callisto is weak to stab
    p.location = "callisto_den"
    won, t1 = fight(p, "callisto", style_pray="melee")
    assert won, ("callisto beaten", f"turns={t1}")
    p2 = fresh_max()
    run(dispatch, p2, "style crush")
    p2.location = "venenatis_lair"
    won, t2 = fight(p2, "venenatis", style_pray="magic")
    assert won, ("venenatis beaten", f"turns={t2}")
    p3 = fresh_max()
    run(dispatch, p3, "style crush")
    p3.location = "vetion_rift"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run(dispatch, p3, "fight vet'ion")
        n = 0
        while p3.combat is not None and p3.hp > 0 and n < 600:
            n += 1
            p3.prayer_points = p3.prayer_max()
            if not p3.prayer_protects("melee"):
                run(dispatch, p3, "pray protect from melee")
                continue
            if p3.hp < 62 and p3.has("shark"):
                run(dispatch, p3, "eat shark")
                continue
            out = run(dispatch, p3, "attack")
            buf.write(out)
    won3 = p3.hp > 0 and p3.combat is None
    assert won3, "vet'ion beaten"
    assert "TWICE-RISEN" in buf.getvalue(), "vet'ion rose twice"
    p4 = fresh_max()
    run(dispatch, p4, "style crush")
    p4.add("antipoison", 10)
    p4.location = "scorpia_pit"
    won, _ = fight(p4, "scorpia", style_pray="melee")
    assert won, "scorpia beaten"
    p5 = fresh_max()
    p5.location = "chaos_ele_lair"
    buf = io.StringIO()
    run(dispatch, p5, "fight chaos elemental")
    n = 0
    disrobed = False
    while p5.combat is not None and p5.hp > 0 and n < 600:
        n += 1
        p5.prayer_points = p5.prayer_max()
        if p5.hp < 62 and p5.has("shark"):
            run(dispatch, p5, "eat shark")
            continue
        out = run(dispatch, p5, "attack")
        if "into the mud" in out:
            disrobed = True
    assert p5.hp > 0 and p5.combat is None, "chaos elemental beaten"
    orig_r = random.random
    random.random = lambda: 0.1
    pdis = fresh_max()
    cmon = dict(MONSTERS["chaos elemental"])
    cmon["name"] = "chaos elemental"
    out = run(_chaos_disrobe, pdis, cmon, 5)
    random.random = orig_r
    assert (
        "into the mud" in out
        and any(v is None for k, v in pdis.equipment.items() if k != "weapon" and k != "ammo")
        or disrobed
    ), ("the tendril disrobes", out)
    pm = fresh_max()  # melee char punches uselessly
    pm.location = "mage_arena"
    mon = dict(MONSTERS["kolodion"])
    mon["name"] = "kolodion"
    mon["cur"] = mon["hp"]
    run(dispatch, pm, "fight kolodion")
    dealt = 0
    for _ in range(12):
        if pm.combat is None:
            break
        before = pm.combat["cur"]
        run(dispatch, pm, "attack")
        if pm.combat is not None:
            dealt += before - pm.combat["cur"]
    assert dealt == 0, ("melee does nothing to kolodion", str(dealt))
    run(dispatch, pm, "flee") if pm.combat else None
    pw = fresh_max("magic")
    pw.location = "mage_arena"
    won, _ = fight(pw, "kolodion", style_pray="magic")
    assert won, "magic wins the arena"
    assert pw.has("god cape") and pw.has("god staff"), "god cape + staff claimed"
    run(pw.equip_item, "god cape", True)
    assert pw.equipment.get("cape") == "god cape", "god cape is the mage's cape"
    mon = dict(MONSTERS["corporeal beast"])
    mon["name"] = "corporeal beast"
    pc = fresh_max()  # whip: not a spear
    dmg_hide = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        run(resolve_player_hit, pc, mon)
        dmg_hide += mon["hp"] - mon["cur"]
    soft = dict(mon)
    soft.pop("corporeal")
    soft["cur"] = soft["hp"]
    dmg_soft = 0
    for _ in range(250):
        soft["cur"] = soft["hp"]
        run(resolve_player_hit, pc, soft)
        dmg_soft += soft["hp"] - soft["cur"]
    assert dmg_hide < dmg_soft * 0.65, (
        "hide halves non-spear damage",
        f"hide={dmg_hide} soft={dmg_soft}",
    )
    pk = fresh_max()
    pk.add("zamorakian spear")
    run(pk.equip_item, "zamorakian spear", True)
    run(dispatch, pk, "style stab")
    pk.location = "corp_cave"
    won, tc = fight(pk, "corporeal beast", style_pray="magic")
    assert won, ("corporeal beast slain by spear", f"turns={tc}")
    pach = Player("Ach")
    pach.bosses = ["callisto", "venenatis", "vet'ion", "corporeal beast"]
    assert "warlord" in earned_achievements(pach), "warlord achievement"
    seen = set()
    pd = fresh_max()
    for boss, want in (
        ("callisto", "tyrannical ring"),
        ("venenatis", "treasonous ring"),
        ("vet'ion", "ring of the gods"),
        ("corporeal beast", "spirit shield"),
    ):
        for _ in range(400):
            out = run(_roll_drops, pd, MONSTERS[boss])
            if want in out:
                seen.add(want)
                break
    assert len(seen) == 4, ("all signature drops appear", str(seen))
    # dragon pickaxe: +3 effective mining
    recorded = []
    orig = gather_chance
    gather_chance = spy
    pw2 = fresh_max()
    pw2.location = "shilo_village"
    run(cmd_mine, pw2, "gem rock")
    base_lvl = recorded[-1]
    pw2.add("dragon pickaxe")
    run(cmd_mine, pw2, "gem rock")
    daxe_lvl = recorded[-1]
    gather_chance = orig
    assert daxe_lvl == base_lvl + 3, (
        "dragon pickaxe grants +3 mining",
        f"{base_lvl} -> {daxe_lvl}",
    )
    # shards -> wards
    pcraft = fresh_max()
    pcraft.add("odium shard", 3)
    pcraft.add("needle")
    pcraft.add("thread", 5)
    out = run(cmd_craft, pcraft, "odium ward")
    assert pcraft.has("odium ward"), ("3 shards craft the odium ward", out)
    # bless at an altar
    pb = fresh_max()
    pb.add("spirit shield")
    pb.add("holy elixir")
    pb.location = "lumbridge_castle"
    out = run(cmd_bless, pb, "")
    assert not pb.has("blessed spirit shield"), ("blessing needs an altar", out)
    pb.location = "lumbridge_church"
    out = run(cmd_bless, pb, "")
    assert pb.has("blessed spirit shield") and not pb.has("spirit shield"), (
        "altar blesses the shield",
        out,
    )
    ps = fresh_max()
    ps.add("tyrannical ring")
    ps.bosses = ["callisto"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.has("tyrannical ring") and "callisto" in ps2.bosses, "ring + boss survive"
