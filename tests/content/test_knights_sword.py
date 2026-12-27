"""The Knight's Sword: pie for Thurgo, blurite from the ice, and the sword."""

from __future__ import annotations

from helpers import kitted, output

from onlyrunes.systems.quests.journal import quest_stage
from onlyrunes.systems.quests.talk import cmd_talk
from onlyrunes.systems.skills.gathering import cmd_mine
from onlyrunes.systems.world.walking import cmd_go


def test_the_quest():
    p = kitted("falador_square", 40)
    out = output(cmd_go, p, "castle")
    assert p.location == "white_knights_castle", f"castle reachable: {out}"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "started", f"squire starts quest: {out}"

    # thurgo wants pie
    p.location = "mudskipper_point"
    out = output(cmd_talk, p, "")
    assert "REDBERRY PIE" in out, f"thurgo asks for pie: {out}"
    assert quest_stage(p, "knights_sword") == "started", "still started"
    p.add("redberry pie")
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "forge", f"pie -> stage forge: {out}"
    assert not p.has("redberry pie"), "pie consumed"

    # mine blurite in the icy cavern
    out = output(cmd_go, p, "cave")
    assert p.location == "icy_cavern", f"icy cavern reachable: {out}"
    for _ in range(20):  # mining can miss; keep swinging
        out = output(cmd_mine, p, "blurite")
        if p.has("blurite ore"):
            break
    assert p.has("blurite ore"), f"blurite mined: {out}"

    # forge the sword
    p.location = "mudskipper_point"
    out = output(cmd_talk, p, "")
    assert "iron bars" in out, f"thurgo lists missing bars: {out}"
    p.add("iron bar", 2)
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "sword", f"sword forged, stage sword: {out}"
    assert p.has("knight's sword"), "has knight's sword"
    assert not p.has("iron bar") and not p.has("blurite ore"), "materials consumed"

    # hand it in — while EQUIPPED, to test the unequip path
    output(p.equip_item, "knight's sword", True)
    assert p.equipment.get("weapon") == "knight's sword", "sword equips"
    smith_before = p.skills["smithing"]
    p.location = "white_knights_castle"
    out = output(cmd_talk, p, "")
    assert quest_stage(p, "knights_sword") == "complete", f"knight's sword complete: {out}"
    assert p.skills["smithing"] - smith_before >= 12725, "12725 smithing xp"
    assert p.equipment.get("weapon") is None and not p.has("knight's sword"), "sword handed over"
