"""Karamja completion: jungle wiring, Saniboch's fee, the gem mine, red
d'hide, dragonfire breath, tokkul trading, and the INFERNO end to end."""

import contextlib
import io
import random

from onlyrunes.content.karamja.fight_caves import cmd_challenge, cmd_next
from onlyrunes.content.karamja.tzhaar import cmd_redeem
from onlyrunes.core.player import Player
from onlyrunes.core.tables import (
    ITEMS,
    MONSTER_EFFECTS,
    MONSTERS,
    REGIONS,
    ROOMS,
    SHOPS,
    TRAVEL_HUBS,
)
from onlyrunes.core.xp import SKILLS, XP_TABLE
from onlyrunes.systems.character.outfits import best_gear_for_style
from onlyrunes.systems.combat.defeat import handle_death
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.commands.dispatch import dispatch
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.crafting import cmd_craft, cmd_tan
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.systems.skills.jewellery import GEM_CUT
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
    while getattr(pl, "combat", None) is not None and pl.hp > 0 and guard < 300:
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
    run(
        dispatch,
        p,
        {"melee": "style slash", "ranged": "style ranged", "magic": "style magic"}[style],
    )
    p.add("shark", 1000)
    return p


def test_karamja():
    for rm in (
        "tai_bwo_wannai",
        "shilo_village",
        "brimhaven_dungeon",
        "dragon_forge",
        "mor_ul_rek",
        "the_inferno",
    ):
        assert rm in ROOMS, f"room {rm} exists"
        assert REGIONS.get(rm) == "Karamja", f"{rm} in Karamja"
    assert (
        ROOMS["brimhaven"]["exits"].get("south") == "tai_bwo_wannai"
        and ROOMS["brimhaven"]["exits"].get("dungeon") == "brimhaven_dungeon"
    ), "brimhaven roads"
    assert ROOMS["karamja_volcano"]["exits"].get("city") == "mor_ul_rek", "volcano hides the city"
    assert TRAVEL_HUBS.get("shilo") == "shilo_village", "shilo travel hub"
    assert "antipoison" in SHOPS["tai_bwo"], "tai bwo sells antipoison"
    poor = Player("Poor")
    poor.members = True
    poor.location = "brimhaven"
    poor.take("coins", poor.count("coins"))
    out = run(cmd_go, poor, "dungeon")
    assert poor.location == "brimhaven" and "875" in out, ("no coins, no dungeon", out)
    rich = fresh_max()
    rich.location = "brimhaven"
    rich.add("coins", 1000)
    c0 = rich.count("coins")
    out = run(cmd_go, rich, "dungeon")
    assert rich.location == "brimhaven_dungeon" and rich.count("coins") == c0 - 875, (
        "875 coins charged on entry",
        out,
    )
    settle(rich)
    pg = fresh_max()
    pg.location = "shilo_village"
    gems = 0
    for _ in range(40):
        out = run(cmd_mine, pg, "gem rock")
        if "uncut" in out:
            gems += 1
    assert gems > 10 and any(pg.has(g) for g in GEM_CUT), ("gem rock pays only in gems", str(gems))
    pr = fresh_max()
    pr.add("red dragonhide", 3)
    pr.add("coins", 1000)
    pr.location = "al_kharid_square"  # tanner
    out = run(cmd_tan, pr, "red dragonhide")
    assert pr.has("red dragon leather"), ("red hide tans", out)
    pr.add("red dragon leather", 5)
    pr.add("needle")
    pr.add("thread", 10)
    out = run(cmd_craft, pr, "red d'hide body")
    assert pr.has("red d'hide body"), ("red d'hide body crafted at 77", out)
    assert (
        ITEMS["red d'hide body"]["equip"]["drange"] > ITEMS["green d'hide body"]["equip"]["drange"]
    ), "red beats green at range"
    steel = dict(MONSTERS["steel dragon"])
    steel["name"] = "steel dragon"
    steel["cur"] = steel["hp"]
    orig_random = random.random
    random.random = lambda: 0.1  # breath branch always fires
    pd = fresh_max()
    pd.hp = pd.max_hp
    naked_dmg = 0
    for _ in range(120):
        pd.hp = pd.max_hp
        run(resolve_monster_hit, pd, steel)
        naked_dmg += pd.max_hp - pd.hp
    run(
        pd.equip_item, "anti-dragon shield", True
    ) if "anti-dragon shield" in pd.inventory else pd.add("anti-dragon shield")
    run(pd.equip_item, "anti-dragon shield", True)
    shielded_dmg = 0
    for _ in range(120):
        pd.hp = pd.max_hp
        out = run(resolve_monster_hit, pd, steel)
        shielded_dmg += pd.max_hp - pd.hp
    random.random = orig_random
    assert shielded_dmg < naked_dmg * 0.45, (
        "anti-dragon shield tames the flames",
        f"naked={naked_dmg} shielded={shielded_dmg}",
    )
    pt = fresh_max()
    pt.poison = 0
    random.random = lambda: 0.1
    run(MONSTER_EFFECTS["tribesman"], pt, MONSTERS["tribesman"], 4)
    random.random = orig_random
    assert pt.poison > 0, "jungle spears poison"
    pt.poison = 0
    pk = fresh_max()
    pk.location = "mor_ul_rek"
    out = run(cmd_redeem, pk, "")
    assert "obsidian cape" in out and "tokkul" in out, ("armoury lists in tokkul", out)
    out = run(cmd_redeem, pk, "obsidian cape")
    assert not pk.has("obsidian cape"), ("poor jalyt refused", out)
    pk.add("tokkul", 9000)
    out = run(cmd_redeem, pk, "obsidian cape")
    assert pk.has("obsidian cape") and pk.count("tokkul") == 0, ("9,000 tokkul buys the cape", out)
    pk.location = "lumbridge_castle"
    out = run(cmd_redeem, pk, "obsidian cape")
    assert "Mor Ul Rek" in out, ("tokkul only spends in the city", out)
    pi = fresh_max("ranged")
    pi.equipment["cape"] = None  # BIS kit includes the infernal cape now
    pi.location = "mor_ul_rek"
    out = run(cmd_go, pi, "inferno")
    assert pi.location == "mor_ul_rek" and "fire cape" in out, ("no fire cape, no furnace", out)
    pi.add("fire cape")
    run(pi.equip_item, "fire cape", True)
    run(cmd_go, pi, "inferno")
    assert pi.location == "the_inferno", "fire cape opens the crack"
    out = run(cmd_challenge, pi, "")
    assert pi.inferno_wave == 1 and pi.combat is not None, ("challenge lights wave 1", out)
    guard = 0
    food = 0
    while pi.inferno_wave and guard < 4000 and pi.hp > 0:
        guard += 1
        pi.prayer_points = pi.prayer_max()
        if pi.combat is None:
            run(cmd_next, pi, "")
            continue
        m = pi.combat
        if m["name"] == "jaltok-jad":
            nxt = m.get("jad_next")
            if nxt and not pi.prayer_protects(nxt):
                nm = {"ranged": "missiles"}.get(nxt, nxt)
                run(dispatch, pi, f"pray protect from {nm}")
                continue
        if pi.hp < 68 and pi.has("shark"):
            food += 1
            run(dispatch, pi, "eat shark")
            continue
        run(dispatch, pi, "attack")
    assert pi.hp > 0 and pi.inferno_wave == 0 and "tzkal-zuk" in pi.bosses, (
        "TzKal-Zuk extinguished",
        f"hp={pi.hp} wave={pi.inferno_wave} guard={guard}",
    )
    assert pi.has("infernal cape"), "infernal cape earned"
    assert "infernal" in earned_achievements(pi), "The Infernal achievement"
    run(pi.equip_item, "infernal cape", True)
    assert (
        pi.equipment.get("cape") == "infernal cape" and ITEMS["infernal cape"]["equip"]["str"] == 6
    ), "infernal cape is BIS"
    pa = fresh_max()
    pa.add("fire cape")
    run(pa.equip_item, "fire cape", True)
    pa.location = "the_inferno"
    pa.inferno_wave = 3
    out = run(cmd_go, pa, "out")
    assert pa.inferno_wave == 0 and "abandoned" in out, ("walking out abandons the run", out)
    pa.inferno_wave = 5
    pa.hp = 0
    out = run(handle_death, pa)
    assert pa.inferno_wave == 0, ("death ends the run", out)
    ps = fresh_max()
    ps.inferno_wave = 4
    ps.add("toktz-xil-ak")
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.inferno_wave == 4 and ps2.has("toktz-xil-ak"), "inferno wave + obsidian survive save"
