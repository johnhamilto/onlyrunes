"""Karamja: jungle roads, Saniboch's fee, gems, red dragonhide, dragons and poison."""

from __future__ import annotations

from helpers import champion, output, rolls, settle, wear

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
from onlyrunes.systems.combat.monster_turn import resolve_monster_hit
from onlyrunes.systems.skills.crafting import cmd_craft, cmd_tan
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.systems.skills.jewellery import GEM_CUT
from onlyrunes.systems.world.walking import cmd_go


def test_the_region_is_on_the_map():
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


def test_the_dungeon_costs_875_coins():
    poor = Player("Poor")
    poor.members = True
    poor.location = "brimhaven"
    poor.take("coins", poor.count("coins"))
    out = output(cmd_go, poor, "dungeon")
    assert poor.location == "brimhaven" and "875" in out, f"no coins, no dungeon: {out}"
    rich = champion()
    rich.location = "brimhaven"
    rich.add("coins", 1000)
    c0 = rich.count("coins")
    out = output(cmd_go, rich, "dungeon")
    assert rich.location == "brimhaven_dungeon" and rich.count("coins") == c0 - 875, (
        f"875 coins charged on entry: {out}"
    )
    settle(rich)


def test_the_gem_mine():
    pg = champion()
    pg.location = "shilo_village"
    gems = 0
    for _ in range(40):
        out = output(cmd_mine, pg, "gem rock")
        if "uncut" in out:
            gems += 1
    assert gems > 10 and any(pg.has(g) for g in GEM_CUT), f"gem rock pays only in gems: {gems}"


def test_red_dragonhide():
    pr = champion()
    pr.add("red dragonhide", 3)
    pr.add("coins", 1000)
    pr.location = "al_kharid_square"  # tanner
    out = output(cmd_tan, pr, "red dragonhide")
    assert pr.has("red dragon leather"), f"red hide tans: {out}"
    pr.add("red dragon leather", 5)
    pr.add("needle")
    pr.add("thread", 10)
    out = output(cmd_craft, pr, "red d'hide body")
    assert pr.has("red d'hide body"), f"red d'hide body crafted at 77: {out}"
    assert (
        ITEMS["red d'hide body"]["equip"]["drange"] > ITEMS["green d'hide body"]["equip"]["drange"]
    ), "red beats green at range"


def _dragon_damage(p):
    """What 120 breaths of a steel dragon take off."""
    steel = MONSTERS["steel dragon"] | {"name": "steel dragon"}
    total = 0
    for _ in range(120):
        p.hp = p.max_hp
        output(resolve_monster_hit, p, steel)
        total += p.max_hp - p.hp
    return total


def test_the_shield_against_dragon_breath():
    pd = champion()
    with rolls(0.1):  # it always breathes
        naked_dmg = _dragon_damage(pd)
        wear(pd, "anti-dragon shield")
        shielded_dmg = _dragon_damage(pd)
    assert shielded_dmg < naked_dmg * 0.45, (
        f"anti-dragon shield tames the flames: naked={naked_dmg} shielded={shielded_dmg}"
    )


def test_tribesmen_poison_you():
    pt = champion()
    pt.poison = 0
    with rolls(0.1):
        output(MONSTER_EFFECTS["tribesman"], pt, MONSTERS["tribesman"], 4)

    assert pt.poison > 0, "jungle spears poison"


def test_tokkul_buys_obsidian():
    pk = champion()
    pk.location = "mor_ul_rek"
    out = output(cmd_redeem, pk, "")
    assert "obsidian cape" in out and "tokkul" in out, f"armoury lists in tokkul: {out}"
    out = output(cmd_redeem, pk, "obsidian cape")
    assert not pk.has("obsidian cape"), f"poor jalyt refused: {out}"
    pk.add("tokkul", 9000)
    out = output(cmd_redeem, pk, "obsidian cape")
    assert pk.has("obsidian cape") and pk.count("tokkul") == 0, f"9,000 tokkul buys the cape: {out}"
    pk.location = "lumbridge_castle"
    out = output(cmd_redeem, pk, "obsidian cape")
    assert "Mor Ul Rek" in out, f"tokkul only spends in the city: {out}"
