"""Cave horrors, and the black mask that makes you fiercer on a slayer task."""

from __future__ import annotations

from helpers import champion, output

from onlyrunes.core.belongings import SlayerTask
from onlyrunes.core.player import Player
from onlyrunes.core.tables import MONSTERS
from onlyrunes.core.xp import XP_TABLE
from onlyrunes.systems.combat.autofight import cmd_fight
from onlyrunes.systems.combat.player_turn import resolve_player_hit
from onlyrunes.systems.combat.victory import _roll_drops
from onlyrunes.systems.skills.slayer import DURADEL_TARGETS


def test_the_level_gate():
    lo = Player("Low")
    lo.members = True
    lo.skills["slayer"] = XP_TABLE[57]
    lo.location = "harmless_caves"
    out = output(cmd_fight, lo, "cave horror")
    assert "58" in out and lo.combat is None, f"slayer 57 refused: {out}"


def test_the_black_mask_drops():
    pd = champion()
    drops = [output(_roll_drops, pd, MONSTERS["cave horror"]) for _ in range(600)]
    assert any("black mask" in out for out in drops), "black mask drops"


def test_the_black_mask_adds_damage_on_a_task():
    pm = champion()
    pm.add("black mask")
    output(pm.equip_item, "black mask", True)
    pm.slayer_task = SlayerTask(monster="cave horror", amount=10, remaining=10)
    mon = dict(MONSTERS["cave horror"])
    mon["name"] = "cave horror"
    mon["cur"] = mon["hp"]
    dmg_mask = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        output(resolve_player_hit, pm, mon)
        dmg_mask += mon["hp"] - mon["cur"]
    pm.equipment["head"] = None
    dmg_bare = 0
    for _ in range(250):
        mon["cur"] = mon["hp"]
        output(resolve_player_hit, pm, mon)
        dmg_bare += mon["hp"] - mon["cur"]
    assert dmg_mask > dmg_bare * 1.05, (
        f"black mask ferocity on task: mask={dmg_mask} bare={dmg_bare}"
    )
    assert "cave horror" in DURADEL_TARGETS, "cave horror on duradel's list"
