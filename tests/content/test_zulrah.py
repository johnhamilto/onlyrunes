"""Zulrah: three forms that each fear another style, venom, and the toxic weapons."""

from __future__ import annotations

from helpers import champion, fight, output, rolls

from onlyrunes.content.tirannwn.zulrah import _zulrah_poison
from onlyrunes.core.tables import ITEMS, MONSTERS, REGIONS, ROOMS, TRAVEL_HUBS
from onlyrunes.systems.combat.formulas import player_attack
from onlyrunes.systems.combat.status import tick_poison
from onlyrunes.systems.combat.turns import monster_turn
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.records.achievements import earned_achievements
from onlyrunes.systems.skills.crafting import cmd_craft
from onlyrunes.web.api import player_from_json, player_to_json


def _zulrah():
    return MONSTERS["zulrah"] | {"name": "zulrah", "cur": MONSTERS["zulrah"]["hp"]}


def test_the_shrine_is_on_the_map():
    for rm in ("zul_andra", "zulrah_shrine"):
        assert rm in ROOMS and rm in REGIONS, f"room {rm} exists"
    assert ROOMS["shilo_village"]["exits"].get("river") == "zul_andra", "shilo river boat"
    assert TRAVEL_HUBS.get("zul-andra") == "zul_andra", "zul-andra travel hub"


def test_three_forms_in_nine_turns():
    mon, pz = _zulrah(), champion()
    colors, forms = {"GREEN": "green", "CRIMSON": "red", "BLUE": "blue"}, []
    for _ in range(9):
        pz.hp = pz.max_hp
        out = output(monster_turn, pz, mon)
        forms += [(name, dict(mon["dbonus"])) for word, name in colors.items() if word in out][:1]
    assert [f[0] for f in forms] == ["green", "red", "blue"], (
        f"three forms in nine turns: {[f[0] for f in forms]}"
    )
    assert forms[0][1]["magic"] == 10 and forms[0][1]["slash"] == 120, "green opens to magic"
    assert forms[1][1]["slash"] == 10 and forms[1][1]["magic"] == 120, "red opens to steel"
    assert forms[2][1]["ranged"] == 10 and forms[2][1]["magic"] == 120, "blue opens to arrows"


def test_venom_and_the_helm_against_it():
    mon = _zulrah()
    with rolls(0.1):
        pv = champion()
        pv.poison = 0
        output(_zulrah_poison, pv, mon, 5)

    assert pv.poison > 0, "zulrah envenoms"
    pv.add("serpentine helm")
    output(pv.equip_item, "serpentine helm", True)
    out = output(tick_poison, pv)
    assert pv.poison == 0 and "harmlessly" in out, f"serpentine helm drinks the venom: {out}"


def test_the_blowpipe_needs_no_ammunition():
    pb = champion("ranged")
    pb.add("toxic blowpipe")
    output(pb.equip_item, "toxic blowpipe", True)
    pb.equipment["ammo"] = None  # no ammo at all
    dummy = dict(MONSTERS["goblin"])
    dummy["name"] = "goblin"
    atk = player_attack(pb, dummy)
    assert atk is not None and atk[0] == "ranged", f"blowpipe shoots without ammo: {atk}"


def test_making_the_toxic_weapons():
    pc = champion()
    pc.add("tanzanite fang")
    pc.add("needle")
    pc.add("thread", 5)
    out = output(cmd_craft, pc, "toxic blowpipe")
    assert pc.has("toxic blowpipe"), f"fang fletches the blowpipe: {out}"
    pc.add("serpentine visage")
    out = output(cmd_craft, pc, "serpentine helm")
    assert pc.has("serpentine helm"), f"visage crafts the helm: {out}"
    pc.add("magic fang")
    out = output(cmd_craft, pc, "trident of the swamp")
    assert not pc.has("trident of the swamp"), f"swamp trident needs the sea trident too: {out}"
    pc.add("trident of the seas")
    out = output(cmd_craft, pc, "trident of the swamp")
    assert pc.has("trident of the swamp") and not pc.has("trident of the seas"), (
        f"fang + trident forge the swamp trident: {out}"
    )
    assert ITEMS["trident of the swamp"]["equip"]["powered"] == 25, (
        "swamp trident is the stronger staff"
    )


def test_the_serpent_falls():
    pk = champion("magic")
    pk.add("trident of the swamp")
    output(pk.equip_item, "trident of the swamp", True)
    pk.add("serpentine helm")
    output(pk.equip_item, "serpentine helm", True)
    pk.add("antipoison", 10)
    pk.location = "zulrah_shrine"
    won, n = fight(pk, "zulrah", eat_below=65)
    assert won, f"zulrah slain by the swamp trident: turns={n}"
    assert "snake_charmer" in earned_achievements(pk), "snake charmer achievement"


def test_what_it_drops():
    seen = set()
    pd = champion()
    for _ in range(500):
        out = output(_roll_drops, pd, MONSTERS["zulrah"])
        for f in ("tanzanite fang", "magic fang", "serpentine visage"):
            if f in out:
                seen.add(f)
    assert len(seen) == 3, f"all three uniques drop: {seen}"


def test_the_spoils_are_saved():
    ps = champion()
    ps.add("toxic blowpipe")
    ps.bosses = ["zulrah"]
    blob = player_to_json(ps)
    ps2 = player_from_json(blob)
    assert ps2.has("toxic blowpipe") and "zulrah" in ps2.bosses, "blowpipe + boss survive"
