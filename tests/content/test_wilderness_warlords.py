"""The wilderness bosses: the three warlords, Scorpia, chaos, Kolodion and the Beast."""

from __future__ import annotations

import pytest
from helpers import champion, do, fight, output, rolls, wear

from onlyrunes.content.morytania.fenkenstrain import cmd_bless
from onlyrunes.content.wilderness.warlords import _chaos_disrobe
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS, REGIONS, ROOMS
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.web.api import player_from_json, player_to_json


def _boss(name):
    return MONSTERS[name] | {"name": name, "cur": MONSTERS[name]["hp"]}


def _fighter(room, style_command, *gear):
    p = champion(room=room)
    wear(p, *gear)
    do(p, style_command)
    return p


def test_the_places_are_on_the_map():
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


@pytest.mark.parametrize(
    ("boss", "room", "style", "pray", "gear"),
    [
        ("callisto", "callisto_den", "style stab", "melee", []),
        ("venenatis", "venenatis_lair", "style crush", "magic", []),
        ("scorpia", "scorpia_pit", "style crush", "melee", []),
        ("corporeal beast", "corp_cave", "style stab", "magic", ["zamorakian spear"]),
    ],
)
def test_it_can_be_beaten(boss, room, style, pray, gear):
    p = _fighter(room, style, *gear)
    p.add("antipoison", 10)
    won, turns = fight(p, boss, pray, eat_below=62)
    assert won, f"{boss} beaten: turns={turns}"


def _fight_and_read(p, boss, pray=None):
    """Fight to the end; everything it said."""
    text = do(p, f"fight {boss}")
    for _ in range(600):
        if p.combat is None or p.hp <= 0:
            break
        p.prayer_points = p.prayer_max()
        if pray and not p.prayer_protects(pray):
            do(p, f"pray protect from {pray}")
        else:
            text += do(p, "eat shark" if p.hp < 62 else "attack")
    return text


def test_vetion_rises_twice():
    p3 = _fighter("vetion_rift", "style crush")
    text = _fight_and_read(p3, "vet'ion", "melee")
    assert p3.hp > 0 and p3.combat is None, "vet'ion beaten"
    assert "TWICE-RISEN" in text, "vet'ion rose twice"


def test_the_chaos_elemental_takes_your_armour():
    p5 = champion(room="chaos_ele_lair")
    _fight_and_read(p5, "chaos elemental")
    assert p5.hp > 0 and p5.combat is None, "chaos elemental beaten"
    with rolls(0.1):
        pdis = champion()
        cmon = dict(MONSTERS["chaos elemental"])
        cmon["name"] = "chaos elemental"
        out = output(_chaos_disrobe, pdis, cmon, 5)
    assert "into the mud" in out, f"the tendril disrobes: {out}"
    assert any(v is None for k, v in pdis.equipment.items() if k not in ("weapon", "ammo")), (
        "a piece of armour is gone"
    )


def test_kolodion_is_hurt_only_by_magic():
    pm = champion(room="mage_arena")
    do(pm, "fight kolodion")
    dealt = 0
    for _ in range(12):
        if pm.combat is None:
            break
        before = pm.combat["cur"]
        do(pm, "attack")
        if pm.combat is not None:
            dealt += before - pm.combat["cur"]
    assert dealt == 0, f"melee does nothing to kolodion: {dealt}"
    do(pm, "flee") if pm.combat else None
    pw = champion("magic")
    pw.location = "mage_arena"
    won, _ = fight(pw, "kolodion", pray="magic")
    assert won, "magic wins the arena"
    assert pw.has("god cape") and pw.has("god staff"), "god cape + staff claimed"
    output(pw.equip_item, "god cape", True)
    assert pw.equipment.get("cape") == "god cape", "god cape is the mage's cape"


def test_the_corporeal_beast_shrugs_off_all_but_spears():
    mon, pc = _boss("corporeal beast"), champion()
    dmg_hide = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        output(resolve_player_hit, pc, mon)
        dmg_hide += mon["hp"] - mon["cur"]
    soft = dict(mon)
    soft.pop("corporeal")
    soft["cur"] = soft["hp"]
    dmg_soft = 0
    for _ in range(250):
        soft["cur"] = soft["hp"]
        output(resolve_player_hit, pc, soft)
        dmg_soft += soft["hp"] - soft["cur"]
    assert dmg_hide < dmg_soft * 0.65, (
        f"hide halves non-spear damage: hide={dmg_hide} soft={dmg_soft}"
    )


def test_all_four_are_an_achievement():
    pach = Player("Ach")
    pach.bosses = ["callisto", "venenatis", "vet'ion", "corporeal beast"]
    assert "warlord" in earned_achievements(pach), "warlord achievement"


@pytest.mark.parametrize(
    ("boss", "want"),
    [
        ("callisto", "tyrannical ring"),
        ("venenatis", "treasonous ring"),
        ("vet'ion", "ring of the gods"),
        ("corporeal beast", "spirit shield"),
    ],
)
def test_what_they_drop(boss, want):
    p = champion()
    drops = (output(_roll_drops, p, MONSTERS[boss]) for _ in range(400))
    assert any(want in text for text in drops), f"{boss}: all signature drops appear: {want}"


def test_wards_and_blessed_shields():
    pcraft = champion()
    pcraft.add("odium shard", 3)
    pcraft.add("needle")
    pcraft.add("thread", 5)
    out = output(cmd_craft, pcraft, "odium ward")
    assert pcraft.has("odium ward"), f"3 shards craft the odium ward: {out}"
    # bless at an altar
    pb = champion()
    pb.add("spirit shield")
    pb.add("holy elixir")
    pb.location = "lumbridge_castle"
    out = output(cmd_bless, pb, "")
    assert not pb.has("blessed spirit shield"), f"blessing needs an altar: {out}"
    pb.location = "lumbridge_church"
    out = output(cmd_bless, pb, "")
    assert pb.has("blessed spirit shield") and not pb.has("spirit shield"), (
        f"altar blesses the shield: {out}"
    )


def test_the_spoils_are_saved():
    ps = champion()
    ps.add("tyrannical ring")
    ps.bosses = ["callisto"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.has("tyrannical ring") and "callisto" in ps2.bosses, "ring + boss survive"
